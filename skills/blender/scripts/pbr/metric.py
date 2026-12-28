"""Metric UVs, measured on triangle edges after the scene and object transforms."""
import hashlib
import numpy as np


class Unsuitable(ValueError):
    pass


def array(items, prop, width, dtype=np.float32):
    a = np.empty(len(items) * width, dtype=dtype)
    items.foreach_get(prop, a)
    return a.reshape(-1, width)


def unit(v):
    n = np.linalg.norm(v)
    if n < 1e-10:
        raise Unsuitable("degenerate")
    return v / n


def weighted_middle(x, area):
    ids = np.argsort(x)
    return x[ids[np.searchsorted(np.cumsum(area[ids]), area.sum() / 2)]]


class Surface:
    def __init__(self, obj, mesh, slot, units):
        self.obj, self.mesh, self.slot = obj, mesh, slot
        self.linear = np.array(obj.matrix_world.to_3x3(), dtype=np.float64) * units
        self.pos = array(mesh.vertices, "co", 3) @ self.linear.T
        self.vi = array(mesh.loops, "vertex_index", 1, np.int32).ravel()
        self.faces = [p for p in mesh.polygons if p.material_index == slot]
        if not self.faces:
            raise Unsuitable("empty_slot")
        self.indices = np.fromiter((i for f in self.faces for i in f.loop_indices), np.int32)
        mesh.calc_loop_triangles()
        idx = array(mesh.loop_triangles, "polygon_index", 1, np.int32).ravel()
        chosen = array(mesh.polygons, "material_index", 1, np.int32).ravel()[idx] == slot
        self.tri = array(mesh.loop_triangles, "loops", 3, np.int32)[chosen]
        t = self.pos[self.vi[self.tri]]
        self.edges = t[:, 1:] - t[:, :1]
        a, b = self.edges[:, 0], self.edges[:, 1]
        self.area = np.linalg.norm(np.cross(a, b), axis=1) * .5
        if not len(self.area) or self.area.sum() < 1e-10 or np.any(self.area < 1e-14):
            raise Unsuitable("degenerate")
        # An orthonormal basis in each triangle's plane, in metres.
        length = np.linalg.norm(a, axis=1)
        basis = np.zeros((len(a), 2, 2))
        basis[:, 0, 0] = length
        basis[:, 1, 0] = (a * b).sum(axis=1) / length
        basis[:, 1, 1] = 2 * self.area / length
        self.inverse = np.linalg.inv(basis)

    def delta(self, xy):
        t = xy[self.tri]
        return t[:, 1:] - t[:, :1]

    def measure(self, xy, tile, pixels):
        # Convert each UV axis back into metres before testing shape. Rectangular
        # textures can have different pixel densities on the two axes.
        d = self.delta(xy)
        if not np.isfinite(d).all():
            raise Unsuitable("bad_uv")
        m = np.linalg.svd(self.inverse @ (d * tile), compute_uv=False)
        texels = np.linalg.svd(self.inverse @ (d * pixels), compute_uv=False)
        bad = (np.abs(m - 1) > .05).any(axis=1)
        def median(v):
            return round(float(weighted_middle(v, self.area)), 5)
        return dict(triangles=len(m), area_m2=round(float(self.area.sum()), 7),
                    ratio=[median(m[:, 1]), median(m[:, 0])],
                    min_ratio=round(float(m[:, 1].min()), 6),
                    deviation_area=round(float(self.area[bad].sum() / self.area.sum()), 7),
                    texels_per_m=[median(texels[:, 1]), median(texels[:, 0])])

    def existing(self):
        layer = self.mesh.uv_layers.active
        if layer is None:
            raise Unsuitable("no_uv")
        xy = array(layer.data, "uv", 2).astype(np.float64)
        d = self.delta(xy)
        if not np.isfinite(d).all() or np.any(np.abs(np.linalg.det(d)) < 1e-14):
            raise Unsuitable("bad_uv")
        lengths = np.linalg.norm(np.linalg.solve(d, self.edges), axis=-1)
        return xy * [weighted_middle(col, self.area) for col in lengths.T]

    def planes(self, wood=False, explicit=False):
        normals = np.array([tuple(p.normal) for p in self.faces])
        axial = np.abs(normals).max(axis=1) > .9999
        parallel = np.abs(normals @ normals[0]) > .9999
        if not explicit and not (axial.all() or parallel.all()):
            raise Unsuitable("complex_uv")
        xy = np.zeros((len(self.mesh.loops), 2))
        for face in self.faces:
            loops = list(face.loop_indices)
            pts = self.pos[self.vi[loops]]
            normal = unit(np.cross(pts, np.roll(pts, -1, axis=0)).sum(axis=0))
            # Use the longest board edge for grain. For coplanar triangles choose
            # a common object axis so a diagonal does not create a new seam.
            if wood and len(loops) == 4:
                edges = np.roll(pts, -1, axis=0) - pts
                tangent = edges[np.argmax(np.linalg.norm(edges, axis=1))]
                if tangent[np.argmax(abs(tangent))] < 0:
                    tangent = -tangent
            else:
                axis = int(np.argmax(np.abs(face.normal)))
                tangent = self.linear[:, 1 if axis == 0 else 0]
            u = unit(tangent - normal * np.dot(normal, tangent))
            v = np.cross(normal, u)
            xy[loops] = np.column_stack((pts @ u, pts @ v))
        return xy

    def cylinder(self):
        # Two matching rings. Measured edge lengths handle elliptical scale,
        # keep a single seam, and avoid box projection across the curved wall.
        local = array(self.mesh.vertices, "co", 3).astype(np.float64)
        ids = np.unique(self.vi[self.indices])
        if len(ids) < 16:
            raise Unsuitable("not_cylinder")
        for axis in range(3):
            heights, ring = np.unique(local[ids, axis].round(6), return_inverse=True)
            if len(heights) != 2:
                continue
            ab = [(axis + 1) % 3, (axis + 2) % 3]
            coords = local[ids][:, ab]
            center = coords.mean(axis=0)
            radii = np.linalg.norm(coords - center, axis=1)
            if not radii.mean() or np.std(radii) > radii.mean() * .018:
                continue
            angles = np.arctan2(*(coords - center).T[::-1])
            rings = [ids[ring == j][np.argsort(angles[ring == j])] for j in (0, 1)]
            if len(rings[0]) != len(rings[1]) or not np.allclose(
                    local[rings[0]][:, ab], local[rings[1]][:, ab], atol=1e-6):
                continue
            path = self.pos[rings[0]]
            seg = np.linalg.norm(np.roll(path, -1, axis=0) - path, axis=1)
            cum = np.r_[0, seg.cumsum()]
            lookup = {vertex: (k, j) for j, row in enumerate(rings) for k, vertex in enumerate(row)}
            height = np.linalg.norm(self.pos[rings[1][0]] - path[0])
            xy = np.zeros((len(self.mesh.loops), 2))
            for face in self.faces:
                loops = list(face.loop_indices)
                indices = [lookup[i] for i in self.vi[loops]]
                if len({j for k, j in indices}) == 1:
                    u = unit(self.linear[:, ab[0]])
                    w = self.linear[:, ab[1]]
                    v = unit(w - u * np.dot(w, u))
                    xy[loops] = self.pos[self.vi[loops]] @ np.stack([u, v], axis=1)
                else:
                    seam = any(k == len(seg) - 1 for k, j in indices)
                    xy[loops] = [(cum[-1 if k == 0 and seam else k], j * height) for k, j in indices]
            return xy
        raise Unsuitable("not_cylinder")

    def calibrate(self, asset, rule):
        mode = rule.get("uv", "auto")
        tile = asset["tile_m"]
        size = asset["maps"]["color"]["size"]
        old = self.mesh.uv_layers.active
        self.before = None
        if old is not None:
            try:
                self.before = self.measure(array(old.data, "uv", 2), tile, size)
            except Unsuitable:
                pass
        seed = f"{self.obj.name}|{self.slot}|{asset['id']}"
        phase = np.frombuffer(hashlib.blake2s(seed.encode(), digest_size=4).digest(), dtype="<u2") / 65536
        methods = ["existing", "cylinder", "box"] if mode == "auto" else [mode]
        for method in methods:
            try:
                if method == "existing":
                    metric = self.existing()
                elif method == "cylinder":
                    metric = self.cylinder()
                else:
                    metric = self.planes(rule["kind"] == "wood", mode == "box")
                if rule["kind"] == "wood" and asset["grain"] == "v" and method != "existing":
                    metric = np.column_stack((-metric[:, 1], metric[:, 0]))
                xy = np.asarray(metric / tile + phase, dtype=np.float32)
                stats = self.measure(xy, tile, size)
                if stats["min_ratio"] < .1 or stats["deviation_area"] > .05:
                    raise Unsuitable("distorted_uv")
                return xy[self.indices], method, stats
            except Unsuitable:
                if method == methods[-1]:
                    raise
