"""Local Principled PBR with physically sized detail layers. No per-object images."""
import bpy


def connect(tree, value, socket):
    if isinstance(value, bpy.types.NodeSocket):
        tree.links.new(value, socket)
    elif socket.type == "RGBA":
        socket.default_value = (*value[:3], 1)
    else:
        socket.default_value = value


class SurfaceNodes:
    def __init__(self, tree, units):
        self.tree = tree
        self.units = units
        self.created = set()

    def node(self, kind, *values, **options):
        n = self.tree.nodes.new("ShaderNode" + kind)
        self.created.add(n)
        for key, value in options.items():
            setattr(n, key, value)
        for i, value in enumerate(values):
            connect(self.tree, value, n.inputs[i])
        return n

    def math(self, op, *args):
        return self.node("Math", *args, operation=op).outputs[0]

    def multiply(self, *args):
        out = args[0]
        for val in args[1:]:
            out = self.math("MULTIPLY", out, val)
        return out

    def add(self, *args):
        out = args[0]
        for val in args[1:]:
            out = self.math("ADD", out, val)
        return out

    def vec(self, op, a, b):
        return self.node("VectorMath", a, b, operation=op).outputs[0]

    def mix(self, factor, a, b, mode="MIX"):
        return self.node("MixRGB", factor, a, b, blend_type=mode).outputs[0]

    def ramp(self, value, low, high, a=0., b=1.):
        return self.node("MapRange", value, low, high, a, b, clamp=True).outputs[0]

    def noise(self, xyz, frequency, detail):
        node = self.node("TexNoise", xyz)
        node.inputs["Scale"].default_value = frequency
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = .65
        return node.outputs[0]

    def bump(self, height, normal, depth, strength):
        n = self.node("Bump")
        for key, val in [("Normal", normal), ("Height", height), ("Distance", abs(depth) / self.units), ("Strength", strength)]:
            connect(self.tree, val, n.inputs[key])
        n.invert = depth < 0
        return n.outputs[0]

    def arrange(self, output):
        # Keep an existing tree's layout intact. Place the new branch below it.
        levels = {}
        def visit(n, i):
            if n not in self.created or levels.get(n, -1) >= i:
                return
            levels[n] = i
            for pin in n.inputs:
                for link in pin.links:
                    visit(link.from_node, i + 1)
        visit(output, 0)
        rows = {}
        y = min((n.location.y for n in self.tree.nodes if n not in self.created), default=1000) - 1050
        for n in list(self.tree.nodes):
            if n not in self.created:
                continue
            if n not in levels:
                self.tree.nodes.remove(n)
                continue
            level = levels[n]
            n.location = (output.location.x - 325 * level, rows.get(level, y))
            rows[level] = n.location.y - {"BSDF_PRINCIPLED": 910, "TEX_IMAGE": 408, "TEX_NOISE": 485,
                                         "MAP_RANGE": 300, "NEW_GEOMETRY": 358}.get(n.type, 256)
            n.select = False


def material(previous, rule, asset, images, uv_name, units, preset):
    kind = rule["kind"]
    layer = rule.get("mode") == "layer"
    label = f"PBR · {asset['id']} · {preset} · {rule['id']}"
    if layer:
        mat = previous.copy()
        mat.name = label
        mat.use_fake_user = False
    else:
        mat = bpy.data.materials.new(label)
        if bpy.app.version < (5, 0):
            mat.use_nodes = True
        mat.node_tree.nodes.clear()
    mat["xqv_pbr"] = asset["id"]
    mat["pbr_preset"] = preset
    mat["tile_metres"] = asset["tile_m"]
    mat["original_material"] = previous.name if previous else ""
    g = SurfaceNodes(mat.node_tree, units)
    if layer:
        out = next(n for n in g.tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        old = out.inputs["Surface"].links[0].from_socket
        out.location.x += 450
    else:
        out = g.node("OutputMaterial")
    uv = g.node("UVMap", uv_map=uv_name, label="米制 UV").outputs[0]
    coord = g.vec("MULTIPLY", uv, (*asset["tile_m"], 1.))
    octaves = {"2K": 2., "4K": 3., "8K": 5.}[preset]
    var = g.noise(coord, .79, octaves)
    # Phase-shift all channels together. The second lookup does not rotate the tangent frame.
    shift = g.vec("ADD", uv, (.439, .716, 0.))
    width = g.ramp(var, .366, .643, .0, .965)
    def sample(role):
        def at(vector):
            return g.node("TexImage", vector, image=images[role], label=role, extension="REPEAT").outputs[0]
        first = at(uv)
        return first if preset == "2K" else g.mix(width, first, at(shift))

    color = sample("color")
    if "tint" in rule:
        value = g.node("RGBToBW", color).outputs[0]
        color = g.mix(1., rule["tint"], g.ramp(value, .005, .25, .42, 1.35), "MULTIPLY")
    color = g.mix(1., color, g.ramp(var, .21, .76, .84, 1.12), "MULTIPLY")
    rough = g.node("RGBToBW", sample("roughness")).outputs[0]
    normal = g.node("NormalMap", .86, sample("normal"), uv_map=uv_name).outputs[0]
    height = sample("height") if "height" in images else None
    if height is not None:
        normal = g.bump(height, normal, .0013 if kind == "metal" else .0024, .36)
    if "metallic" in images:
        metal = g.node("RGBToBW", sample("metallic")).outputs[0]
    else:
        metal = .63 if kind == "metal" and "tint" in rule else (.18 if kind == "metal" else 0.)
    effects = rule.get("effects", {})
    geo = g.node("NewGeometry")
    world = g.vec("MULTIPLY", geo.outputs["Position"], (units,) * 3)
    grain = g.noise(coord, 84., octaves)
    if effects.get("wear"):
        edge = g.ramp(geo.outputs["Pointiness"], .509, .617)
        irregular = g.add(g.multiply(.56, grain), g.multiply(.45, g.noise(coord, 13., octaves)),
                          g.multiply(.173, edge))
        wear = g.multiply(effects["wear"], g.ramp(irregular, .608, .725))
        under = {"metal": (.283, .253, .213), "wood": (.304, .195, .107)}.get(kind, (.28, .26, .231))
        color = g.mix(wear, color, under)
        rough = g.add(rough, g.multiply(wear, -.194 if kind == "metal" else .125))
        normal = g.bump(wear, normal, -.00062, .69)
    if effects.get("scratches"):
        axis = (1.8, 76., 1.) if asset["grain"] == "u" else (76., 1.8, 1.)
        thin = g.noise(g.vec("MULTIPLY", coord, axis), 8.6, 2.)
        marks = g.multiply(g.ramp(thin, .644, .73), g.ramp(g.noise(coord, 7., 2.), .389, .64),
                           effects["scratches"])
        color = g.mix(marks, color, (.391, .373, .353))
        normal = g.bump(marks, normal, -.00051, .73)
        rough = g.add(rough, g.multiply(-.15, marks))
    if effects.get("dirt"):
        field = g.vec("MULTIPLY", world, (1., 1., .21)) if kind == "wall" else world
        flecks = g.add(g.multiply(.63, g.noise(field, 3.83, octaves)), g.multiply(.37, grain))
        dirt = g.multiply(effects["dirt"], g.ramp(flecks, .381, .68))
        color = g.mix(dirt, color, (.319, .254, .193), "MULTIPLY")
        rough = g.add(rough, g.multiply(.159, dirt))
        normal = g.bump(flecks, normal, .00063, effects["dirt"] * .6)
    coat = 0.
    if effects.get("puddles"):
        z = g.node("SeparateXYZ", geo.outputs["True Normal"]).outputs["Z"]
        patch = g.add(g.multiply(.716, g.noise(world, .71, octaves)),
                      g.multiply(.201, g.noise(world, 4.86, 3.)), g.multiply(.083, grain))
        spots = rule.get("wet_spots_m", [])
        if spots:
            region = 0.
            for x, y, z0, r in spots:
                distance = g.node("VectorMath", world, (x, y, z0), operation="DISTANCE").outputs["Value"]
                region = g.math("MAXIMUM", region, g.ramp(distance, .09 * r, r, 1., 0.))
            patch = g.add(patch, g.multiply(.417, region))
            water = g.multiply(g.ramp(patch, .59, .706), g.ramp(region, 0., .167))
        else:
            water = g.ramp(patch, .506, .62)
        wet = g.multiply(effects["puddles"], water, g.ramp(z, .88, .997))
        color = g.mix(wet, color, (.441, .475, .508), "MULTIPLY")
        rough = g.add(g.multiply(rough, g.math("SUBTRACT", 1., wet)), g.multiply(wet, .114))
        coat = g.multiply(.783, wet)
    bsdf = g.node("BsdfPrincipled")
    for key, value in [("Base Color", color), ("Roughness", g.ramp(rough, .066, .96, .066, .96)),
                       ("Normal", normal), ("Metallic", metal), ("Coat Weight", coat),
                       ("Coat Roughness", .105), ("Coat Normal", geo.outputs["True Normal"] if effects.get("puddles") else normal)]:
        connect(g.tree, value, bsdf.inputs[key])
    shader = bsdf.outputs[0]
    if layer:
        shader = g.node("MixShader", rule.get("strength", .35), old, shader, label="保留原材质").outputs[0]
    connect(g.tree, shader, out.inputs["Surface"])
    if layer:
        g.created.add(out)
    g.arrange(out)
    return mat
