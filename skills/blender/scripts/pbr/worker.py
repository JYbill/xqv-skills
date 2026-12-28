"""Blender subprocess entry. Read the entire plan before mutating any datablock."""
import collections
import csv
import json
from pathlib import Path
import sys
import tempfile
import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import check_sources, snapshot, verify, write_json
from library import Catalog, Textures, sha256
from metric import Surface, Unsuitable
from rules import config, decide, match, require
from shading import material


REASONS = {
    "protected": "已有手工细节或项目保护标记", "linked": "链接、覆盖或实例数据",
    "special": "标签、玻璃、照明等特殊表面", "complex": "保留现有着色节点",
    "authored": "已有 PBR、资产材质或法线贴图", "optimized": "已由脚本处理",
    "unsupported": "非静态网格或包含改变拓扑的修改器", "hidden": "当前帧隐藏",
    "partial": "几何跨出指定范围", "unknown": "名称不足以识别",
    "conflicting_names": "物体或材质名称指向不同类别", "conflicting_rules": "命中多条项目规则",
    "empty_slot": "该槽没有面", "no_uv": "无原 UV", "bad_uv": "原 UV 无效",
    "too_many_uv": "没有可新增的 UV 通道", "complex_uv": "复杂表面需要人工展开",
    "distorted_uv": "校准后比例偏差仍过大", "not_cylinder": "无法可靠识别圆柱",
    "degenerate": "存在退化面或无效缩放", "missing_asset": "本地没有对应材质",
    "ambiguous_asset": "有多种候选材质，请指定", "missing_channels": "缺少颜色、粗糙度或法线",
    "dx_normal": "需要 OpenGL 法线", "category_mismatch": "材质库类别不匹配",
    "ambiguous_maps": "同一通道有多个候选", "missing_scale": "未提供物理尺寸",
    "bad_image": "贴图无法正常读取", "invalid_path": "贴图路径无效",
    "no_layer": "没有可保留的原着色器", "out_of_scope": "未列入项目处理规则",
    "implicit_uv": "新增首张 UV 可能改变旧材质", "animated": "包含动画或约束，不能保证静态尺寸",
    "cross_collection": "该物体同时属于处理范围之外的集合",
}


def unsafe(mat, rule):
    layer = rule.get("mode") == "layer"
    if not mat:
        return "no_layer" if layer else None
    if mat.get("xqv_pbr"):
        return "optimized"
    if mat.get("pbr_keep"):
        return "protected"
    if mat.library or mat.override_library:
        return "linked"
    if mat.asset_data or mat.get("Source") or mat.get("Tile_m"):
        return "authored"
    tree = mat.node_tree
    if mat.animation_data or mat.diffuse_color[3] < .999:
        return "special"
    if not tree or (bpy.app.version < (5, 0) and not mat.use_nodes):
        return "no_layer" if layer else None
    if tree.animation_data:
        return "protected"
    outputs = [n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"]
    if len(outputs) != 1 or not outputs[0].inputs["Surface"].is_linked:
        return "complex"
    out = outputs[0]
    if out.inputs["Volume"].is_linked or out.inputs["Displacement"].is_linked:
        return "protected"
    bs = out.inputs["Surface"].links[0].from_node
    if not out.is_active_output or bs.type not in {"BSDF_PRINCIPLED", "BSDF_DIFFUSE"}:
        return "complex"
    for pin, normal in [("Alpha", 1), ("Transmission Weight", 0), ("Emission Strength", 0)]:
        if pin in bs.inputs:
            socket = bs.inputs[pin]
            if socket.is_linked or abs(socket.default_value - normal) > 1e-6:
                return "special"
    types = {n.type for n in tree.nodes}
    if types & {"NORMAL_MAP", "GROUP"}:
        return "authored"
    for pin in ("Coat Weight", "Sheen Weight", "Subsurface Weight", "Thin Film Thickness", "Anisotropic IOR Level"):
        if pin in bs.inputs and (bs.inputs[pin].is_linked or bs.inputs[pin].default_value > 1e-6):
            return "authored"
    if not layer and (len(tree.nodes) > 2 or any(ip.is_linked for ip in bs.inputs)):
        return "complex"
    return None


def selection(job, data):
    scene = bpy.context.scene
    groups = {g.name: g for g in scene.collection.children_recursive}
    groups[scene.collection.name] = scene.collection
    scope = data["scope"]
    expect = data.get("expect", {})
    if "frame" in expect:
        require(scene.frame_current == expect["frame"], "工程保存帧与项目映射不符")
    if "camera" in expect:
        require(scene.camera and scene.camera.name == expect["camera"], "相机与项目映射不符")
    if "collection" in expect:
        require(expect["collection"] in groups, "工程缺少映射要求的集合")
    for names in (scope.get("collections"), job["collections"]):
        if names:
            require(set(names) <= groups.keys(), f"未找到指定集合 {sorted(set(names) - groups.keys())}")
    filters = [{o for name in names for o in groups[name].all_objects}
               for names in (scope.get("collections"), job["collections"]) if names]
    if scope.get("objects"):
        filters.append({o for o in scene.objects if match(scope["objects"], [o.name])})
    return set.intersection(*filters) if filters else None


def intersects(obj, graph, bounds, units):
    if bounds is None:
        return "in"
    ev = obj.evaluated_get(graph)
    m = np.asarray(ev.matrix_world)
    pts = (np.asarray(ev.bound_box) @ m[:3, :3].T + m[:3, 3]) * units
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    if np.any(hi < bounds[:3]) or np.any(lo > bounds[3:]):
        return "out"
    if np.any(lo < bounds[:3] - 1e-6) or np.any(hi > bounds[3:] + 1e-6):
        return "partial"
    return "in"


def obj_reason(obj):
    if obj.get("pbr_keep") or obj.data.get("pbr_keep"):
        return "protected"
    if obj.library or obj.override_library or obj.data.library or obj.instance_type != "NONE":
        return "linked"
    parent = obj
    while parent:
        if parent.animation_data or parent.constraints:
            return "animated"
        parent = parent.parent
    if obj.data.shape_keys or obj.data.animation_data or any(
            m.type not in {"BEVEL", "WEIGHTED_NORMAL", "NORMAL_EDIT", "EDGE_SPLIT", "TRIANGULATE"}
            for m in obj.modifiers):
        return "unsupported"
    if len(obj.data.uv_layers) >= 8:
        return "too_many_uv"
    if not obj.data.uv_layers:
        # A first active UV can change the appearance of untouched slots or
        # a layered shader even though no original node or UV was edited.
        for slot in obj.material_slots:
            if slot.material and slot.material.node_tree:
                for n in slot.material.node_tree.nodes:
                    if (n.type == "TEX_IMAGE" and not n.inputs["Vector"].is_linked
                            or n.type == "TEX_COORD" and n.outputs["UV"].is_linked
                            or n.type in {"GROUP", "UVMAP", "NORMAL_MAP", "TANGENT"}):
                        return "implicit_uv"
    return None


def memberships(scene, filters):
    """Resolve inherited collection rules and protect collection instances."""
    groups = collections.defaultdict(set)
    renderable, outside = set(), set()
    def visit(group, chain, visible):
        hierarchy = chain | {group}
        visible = visible and not group.hide_render
        path = {g.name for g in hierarchy}
        external = any(names and not path.intersection(names) for names in filters)
        for ob in group.objects:
            groups[ob].update(hierarchy)
            if visible:
                renderable.add(ob)
            if external:
                outside.add(ob)
        for sub in group.children:
            visit(sub, hierarchy, visible)
    visit(scene.collection, set(), True)
    instances = {o.instance_collection for o in bpy.data.objects if o.instance_collection}
    instanced = {o for group in instances for o in group.all_objects}
    return groups, renderable, outside, instanced


def rows_csv(path, rows):
    keys = ["object", "slot", "material", "kind", "asset", "rule", "mode", "uv", "tile_m",
            "texels_per_m", "reason", "note", "result"]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for item in rows:
            row = dict(item, texels_per_m=item.get("density", {}).get("texels_per_m", ""))
            # CSV may be opened in a spreadsheet. Keep original names verbatim in JSON.
            for k, v in row.items():
                if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")):
                    row[k] = "'" + v
            w.writerow(row)


def plan(job, data, catalog):
    scene = bpy.context.scene
    units = scene.unit_settings.scale_length
    bounds = data["scope"].get("bounds_m")
    if bounds:
        bounds = np.asarray(bounds)
    selected = selection(job, data)
    filters = (data["scope"].get("collections"), job["collections"])
    hierarchy, renderable, outside, instanced = memberships(scene, filters)
    multi_scene = {ob for other in bpy.data.scenes if other != scene for ob in other.objects}
    graph = bpy.context.evaluated_depsgraph_get()
    plan_rows, skipped, todo = [], [], []
    excluded = collections.Counter()
    for o in sorted(scene.objects, key=lambda ob: ob.name):
        if o.type != "MESH" or (selected is not None and o not in selected):
            excluded["non_mesh" if o.type != "MESH" else "filter"] += 1
            continue
        if o not in renderable or o.hide_render or o.hide_viewport or not o.visible_get():
            excluded["hidden"] += 1
            continue
        presence = intersects(o, graph, bounds, units)
        if presence == "out":
            excluded["outside"] += 1
            continue
        groups = hierarchy[o]
        names = sorted(g.name for g in groups)
        lock = "partial" if presence == "partial" else obj_reason(o)
        if o in instanced or o in multi_scene:
            lock = "linked"
        if o in outside:
            lock = "cross_collection"
        if any(g.get("pbr_keep") for g in groups):
            lock = "protected"
        layer_name = "PBR metres"
        suffix = 0
        while layer_name in o.data.uv_layers:
            suffix += 1
            layer_name = f"PBR metres {suffix}"
        for i, slot in enumerate(list(o.material_slots) or [None]):
            mat = slot.material if slot else None
            name = mat.name if mat else ""
            row = dict(object=o.name, material=name, slot=i, collections=names)
            rule, reason = decide(data, o.name, name, names)
            if mat and mat.get("xqv_pbr"):
                reason = "optimized"
            if rule:
                row.update(rule=rule["id"], kind=rule["kind"], mode=rule.get("mode", "replace"))
                if "asset" in rule:
                    row["asset"] = rule["asset"]
            reason = lock or reason
            if not reason:
                reason = unsafe(mat, rule)
            if not reason:
                asset, reason = catalog.lookup(rule)
                if asset:
                    row["asset"] = asset["id"]
                    if asset.get("detail"):
                        row["detail"] = asset["detail"]
            if not reason:
                try:
                    area = Surface(o, o.data, i, units)
                    xy, uv, density = area.calibrate(asset, rule)
                except Unsuitable as e:
                    reason = str(e)
            if reason:
                row.update(reason=reason, note=REASONS[reason])
                skipped.append(row)
            else:
                row.update(uv_layer=layer_name, uv=uv, density=density, old_uv_if_reused=area.before,
                           tile_m=asset["tile_m"], effects=rule.get("effects", {}))
                plan_rows.append(row)
                todo.append((o, i, mat, rule, asset, area.indices, xy, row))
    report = dict(source=job["source"], input_sha256=job["input_sha256"], preset=job["preset"],
                   frame=scene.frame_current, metres_per_unit=units, map=data, collections=job["collections"],
                   library=job["library"], supplements=job["supplements"], map_sha256=job.get("map_sha256"),
                  excluded_objects=dict(excluded), matched_objects=len({c["object"] for c in plan_rows}),
                  matched_slots=len(plan_rows), skipped_slots=len(skipped),
                  reasons=dict(collections.Counter(c["reason"] for c in skipped)),
                  assets={a["id"]: a for a in catalog.items.values() if "maps" in a},
                  matches=plan_rows, skipped=skipped)
    return report, todo


def add_uv(me, name):
    layers = me.uv_layers
    active = layers.active_index
    render = next((v.name for v in layers if v.active_render), None)
    clone = next((v.name for v in layers if v.active_clone), None)
    layer = layers.new(name=name, do_init=False)
    require(layer and layer.name == name, f"新增 UV 失败 {me.name}")
    if active >= 0:
        layers.active_index = active
    if render:
        layers[render].active_render = True
    if clone:
        layers[clone].active_clone = True
    return layer


def apply(report, todo, output):
    report["baseline"] = snapshot(report["matches"])
    shader_cache = {}
    with tempfile.TemporaryDirectory(prefix="pbr-", dir=output.parent) as folder:
        images = Textures(Path(folder), output.parent)
        prepared = {}
        for o, slot, mat, rule, asset, indices, xy, row in todo:
            if o not in prepared:
                if o.data.users > 1:
                    o.data = o.data.copy()
                layer = add_uv(o.data, row["uv_layer"])
                prepared[o] = (layer, np.zeros((len(o.data.loops), 2), dtype=np.float32))
            layer, values = prepared[o]
            values[indices] = xy
            key = (row["material"], row["kind"], asset["id"], row["uv_layer"], json.dumps(rule, sort_keys=True))
            if key not in shader_cache:
                shader_cache[key] = material(mat, rule, asset, images.get(asset), row["uv_layer"],
                                             report["metres_per_unit"], report["preset"])
            result = shader_cache[key]
            if not o.material_slots:
                o.data.materials.append(result)
            else:
                o.material_slots[slot].link = "OBJECT"
                o.material_slots[slot].material = result
            row["result"] = result.name
        for o, (layer, values) in prepared.items():
            layer.data.foreach_set("uv", values.ravel())
            o.data.update()
        report["textures"] = images.records
        bpy.context.view_layer.update()
        check_sources(report["assets"])
        require(not output.exists(), f"拒绝覆盖 {output}")
        result = bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True, relative_remap=True, copy=True)
        require("FINISHED" in result and output.is_file(), "另存失败")


def run(step, job):
    if step == "verify":
        verify(job)
        return
    require(step in {"preview", "apply"}, "未知操作")
    require(Path(bpy.data.filepath).resolve() == Path(job["source"]), "输入文件不一致")
    output = Path(job["output"])
    if job["config"]:
        require(sha256(Path(job["config"])) == job["map_sha256"], "项目映射已更改，请重新预览")
    data = config(job["config"])
    if step == "apply":
        require(set(data["scope"]) & {"bounds_m", "collections", "objects"} or job["collections"] or job["all"], "请明确处理范围，空配置不允许全场写入")
    catalog = Catalog(job, data)
    for entry in catalog.items.values():
        require(not output.parent.is_relative_to(Path(entry["folder"])), "输出目录不能放在素材文件夹内")
    report, todo = plan(job, data, catalog)
    print(f"命中 {report['matched_objects']} 个物体 / {len(todo)} 个槽。跳过 {report['skipped_slots']} 个槽", flush=True)
    print("跳过原因", report["reasons"], flush=True)
    report["mode"] = step
    root = output.parent
    rows_csv(root / "skipped.csv", report["skipped"])
    rows_csv(root / "matched.csv", report["matches"])
    write_json(root / "plan.json", report)
    if step == "apply" and todo:
        apply(report, todo, output)
        rows_csv(root / "matched.csv", report["matches"])
        write_json(root / "plan.json", report)


if __name__ == "__main__":
    action, encoded = sys.argv[sys.argv.index("--") + 1:]
    run(action, json.loads(encoded))
