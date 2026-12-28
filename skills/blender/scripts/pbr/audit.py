"""Compare the saved scene to the input, and check actual packed pixels and graph connections."""
import collections
import hashlib
import json
from pathlib import Path
import bpy
import numpy as np

from library import sha256
from metric import Surface, array
from rules import require


def write_json(path, content):
    path.write_text(json.dumps(content, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def fingerprint(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def shader_key(mat):
    rows = [mat.name, list(mat.diffuse_color), mat.metallic, mat.roughness]
    tree = mat.node_tree
    if tree:
        nodes = []
        for n in tree.nodes:
            node = [n.name, n.type]
            for attr in ("operation", "uv_map", "blend_type", "projection", "mute"):
                if hasattr(n, attr):
                    node.append(getattr(n, attr))
            for attr in ("image", "node_tree"):
                data = getattr(n, attr, None)
                if data:
                    node.append(data.name)
            if hasattr(n, "color_ramp"):
                node.append([n.color_ramp.interpolation, [(e.position, list(e.color)) for e in n.color_ramp.elements]])
            for p in n.inputs:
                val = getattr(p, "default_value", None)
                if isinstance(val, (float, int, str)):
                    node.append(val)
                elif hasattr(val, "__iter__") and not hasattr(val, "name"):
                    try:
                        node.append(tuple(float(x) for x in val))
                    except (TypeError, ValueError):
                        pass
            nodes.append(node)
        rows.extend([sorted(nodes), sorted((q.from_node.name, q.from_socket.identifier,
                                           q.to_node.name, q.to_socket.identifier) for q in tree.links)])
    return fingerprint(rows)


def snapshot(changes):
    """Ignore only the new UV and target bindings. Check every other slot, including off-site instances."""
    scene = bpy.context.scene
    affected = {(c["object"], c["slot"]) for c in changes}
    new_uv = {c["object"]: c["uv_layer"] for c in changes}
    meshes, materials, rows, lights = {}, {}, {}, {}
    memberships = collections.defaultdict(list)
    for group in [scene.collection, *scene.collection.children_recursive]:
        for member in group.objects:
            memberships[member].append(group.name)
    for o in scene.objects:
        rec = [o.type, list(o.location), list(o.scale), list(o.rotation_euler), list(o.rotation_quaternion),
               o.rotation_mode, o.parent.name if o.parent else "", o.hide_render,
               sorted(memberships[o])]
        slots = []
        for i, slot in enumerate(o.material_slots):
            if (o.name, i) in affected:
                continue
            m = slot.material
            slots.append([i, slot.link, m.name if m else None])
            if m and m.name not in materials:
                materials[m.name] = shader_key(m)
        rec.append(slots)
        if o.type == "MESH":
            me = o.data
            key = (me.as_pointer(), new_uv.get(o.name))
            if key not in meshes:
                h = hashlib.sha256()
                for seq, attr, count, dtype in [(me.vertices, "co", 3, np.float32),
                                                (me.loops, "vertex_index", 1, np.int32),
                                                (me.polygons, "loop_start", 1, np.int32),
                                                (me.polygons, "material_index", 1, np.int32)]:
                    h.update(array(seq, attr, count, dtype).tobytes())
                for layer in me.uv_layers:
                    if layer.name != key[1]:
                        h.update(layer.name.encode())
                        h.update(bytes([layer.active, layer.active_render, layer.active_clone]))
                        h.update(array(layer.data, "uv", 2).tobytes())
                meshes[key] = h.hexdigest()
            rec.append(meshes[key])
        if o.type == "LIGHT":
            lights[o.name] = [o.data.type, o.data.energy, list(o.data.color), o.data.use_shadow]
        if o.type == "CAMERA":
            rec.append([o.data.lens, o.data.sensor_width, o.data.shift_x, o.data.shift_y, o.data.type])
        rows[o.name] = rec
    cam = scene.camera
    return dict(objects=len(rows), geometry_and_other_slots=fingerprint(rows),
                original_shaders=fingerprint(materials), lights=fingerprint(lights),
                frame=scene.frame_current, camera=cam.name if cam else None,
                camera_matrix=[list(x) for x in cam.matrix_world] if cam else None,
                metres=scene.unit_settings.scale_length,
                output=[scene.render.engine, scene.render.resolution_x, scene.render.resolution_y,
                        scene.render.resolution_percentage, scene.render.use_simplify, scene.view_settings.look,
                        scene.view_settings.exposure, scene.view_settings.view_transform, scene.cycles.samples,
                        scene.cycles.use_denoising, scene.cycles.filter_width, scene.cycles.adaptive_threshold])


def check_sources(assets):
    for a in assets.values():
        for image in a["maps"].values():
            require(sha256(Path(image["path"])) == image["sha256"], f"素材校验失败 {image['path']}")


def wired(mat):
    out = next(n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    seen, queue = set(), [out]
    while queue:
        node = queue.pop()
        if node in seen:
            continue
        seen.add(node)
        for ip in node.inputs:
            queue.extend(l.from_node for l in ip.links)
    return seen


def check_images(expected):
    pending = {item["image"]: item for item in expected}
    images, broken = [], []
    for im in bpy.data.images:
        if not im.users or im.source not in {"FILE", "TILED", "MOVIE", "SEQUENCE"}:
            continue
        packed = bool(im.packed_file)
        filename = Path(bpy.path.abspath(im.filepath, library=im.library))
        if not packed:
            paths = ([Path(str(filename).replace("<UDIM>", str(tile.number))) for tile in im.tiles]
                     if im.source == "TILED" else [filename])
            if not all(p.is_file() for p in paths):
                broken.append(im.name)
                continue
        size = list(im.size)
        if min(size) < 1 or not im.has_data:
            broken.append(im.name)
            continue
        data = pending.pop(im.name, None)
        checksum = hashlib.sha256(im.packed_file.data).hexdigest() if packed else None
        if data:
            require(packed and size == data["size"] and im.colorspace_settings.name == data["space"],
                    f"贴图规格不符 {im.name}")
            require(checksum == data["sha256"], f"内嵌贴图不符 {im.name}")
        images.append(dict(image=im.name, size=size, packed=packed, space=im.colorspace_settings.name,
                           sha256=checksum, filepath=im.filepath))
        if not im.is_dirty:
            im.buffers_free()
    return dict(count=len(images), packed=sum(r["packed"] for r in images),
                missing=sorted(set(broken) | pending.keys()), images=images)


def measured(o, me, item, asset, scale):
    face = Surface(o, me, item["slot"], scale)
    xy = array(me.uv_layers[item["uv_layer"]].data, "uv", 2)
    return face.measure(xy, asset["tile_m"], asset["maps"]["color"]["size"])


def verify(job):
    root = Path(job["output"]).parent
    report = json.loads((root / "plan.json").read_text(encoding="utf-8"))
    changes = report["matches"]
    require(Path(bpy.data.filepath).resolve() == Path(job["output"]), "回读了错误的工程")
    b = snapshot(changes)
    a = report["baseline"]
    require(b == a, f"保留项发生变化 {[k for k in a if a[k] != b.get(k)]}")
    check_sources(report["assets"])
    textures = check_images(report["textures"])
    write_json(root / "images.json", textures)
    require(not textures["missing"], f"贴图缺失 {textures['missing']}")
    objs = {o.name: o for o in bpy.context.scene.objects}
    graph = bpy.context.evaluated_depsgraph_get()
    stats, verified = [], set()
    for c in changes:
        o = objs[c["object"]]
        m = o.material_slots[c["slot"]].material
        require(m and m.name == c["result"] and m.get("xqv_pbr") == c["asset"], f"材质未正确绑定 {o.name}")
        if m.name not in verified:
            nodes = wired(m)
            active = {n.image.name for n in nodes if n.type == "TEX_IMAGE" and n.image}
            needed = {q["image"] for q in report["textures"] if q["asset"] == c["asset"]}
            require(needed and needed <= active, f"材质贴图未连接 {m.name}")
            require(any(n.type == "UVMAP" and n.uv_map == c["uv_layer"] for n in nodes), f"UV 未接通 {m.name}")
            require(any(n.type == "NORMAL_MAP" and n.uv_map == c["uv_layer"] for n in nodes),
                    f"切线法线使用了错误的 UV {m.name}")
            if c["mode"] == "layer":
                require(any(n.type == "MIX_SHADER" and n.label == "保留原材质"
                            and n.inputs[1].is_linked and n.inputs[2].is_linked for n in nodes),
                        f"旧着色器未保留 {m.name}")
            if c["effects"].get("puddles"):
                require(any(n.type == "BSDF_PRINCIPLED" and n.inputs["Coat Weight"].is_linked for n in nodes),
                        f"局部积水未接入 {m.name}")
            verified.add(m.name)
        asset = report["assets"][c["asset"]]
        actual = measured(o, o.data, c, asset, b["metres"])
        require(actual == c["density"], f"保存后 UV 发生变化 {o.name}")
        evaluated = measured(o, o.evaluated_get(graph).data, c, asset, b["metres"]) if o.modifiers else actual
        stats.append(dict(object=o.name, slot=c["slot"], base=actual, evaluated=evaluated))
    surfaces = [row["evaluated"] for row in stats]
    total_area = sum(s["area_m2"] for s in surfaces)
    deviation = sum(s["deviation_area"] * s["area_m2"] for s in surfaces)
    review = [[q["object"], q["slot"]] for q in stats if q["evaluated"]["deviation_area"] > .05]
    write_json(root / "verified.json", dict(status="verified", source_sha256=job["input_sha256"],
               output_sha256=sha256(Path(job["output"])), snapshot=b, textures=textures["count"],
               evaluated_area_m2=total_area, deviation_area=deviation / total_area if total_area else None,
               review_uv=review,
               new_materials=len(verified), verified_slots=len(stats), measured=stats))
    if review:
        print(f"修改器生效后 {len(review)} 个槽的 UV 偏差面积超过 5%，请查看 verified.json 内的 review_uv")
    print(f"复核通过 · {len(stats)} 个材质槽，{len(verified)} 种材质，{textures['count']} 张可读贴图", flush=True)
