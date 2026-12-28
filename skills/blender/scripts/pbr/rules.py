"""Scene-independent naming rules and project-specific overrides."""
import fnmatch
import json
import math
from pathlib import Path
import re

# Known physical footprints in metres. Never assign a guessed size to another scan.
KNOWN = {
    "smooth_concrete_floor": ("floor", 2.0),
    "worn_concrete_floor": ("wall", 2.0),
    "rusty_painted_metal": ("metal", 2.2),
    "blue_metal_plate": ("metal", 2.5),
    "snow_02": ("ice", 2.0),
    "rough_wood": ("wood", 0.5),
}
DEFAULTS = dict(floor="smooth_concrete_floor", wall="worn_concrete_floor",
                metal="blue_metal_plate", wood="rough_wood", ice="snow_02")
NAMES = {
    "wall": ("wall walls masonry plaster drywall partition facade brickwork", "墙 墙面 墙体 墙板 外墙 内墙 墙裙 混凝土墙"),
    "floor": ("floor flooring ground pavement screed sidewalk slab", "地面 地坪 地板 路面 水泥地 混凝土地"),
    "metal": ("metal metallic steel iron aluminium aluminum alum copper brass zinc galvanized girder rebar", "金属 钢板 钢管 钢制 钢门 铁门 铁管 钢梁 钢柱 铁皮 铝合金 不锈钢 铜管"),
    "wood": ("wood wooden timber birch oak pine walnut plywood lumber hardwood pallet planks plank", "木料 木材 木板 木质 木门 木制 木箱 木托盘 木地板 木墙 松木 桦木 橡木"),
    "ice": ("snow frost ice rime", "冰霜 结霜 积雪 冰面"),
    "stone": ("stone marble granite limestone", "石材 花岗岩 大理石"),
    "brick": ("brick bricks", "红砖 砖块"),
    "asphalt": ("asphalt tarmac", "沥青"),
}
SPECIAL = ("decal label sticker lettering logo sign signage text marker stripe stencil light lamp bulb "
           "handpainted handmade handcrafted customdetail mural puddle puddles grime stain scratches "
           "emissive neon led glass transparent water liquid foil film wrap curtain skin sky smoke fog volume "
           "rubber plastic carton cardboard paper cloth fabric tape graffiti stripe mirror cable").split()
SKIP_ZH = "贴花 贴纸 污渍 水渍 积水 手绘 手工 涂鸦 壁画 划痕 字样 标志 标识 标签 铭牌 标线 玻璃 透明 灯 光源 发光 塑料 橡胶 烟雾 包装膜 门帘".split()
SELECT = {"object", "material", "collection"}
EFFECTS = {"dirt", "wear", "scratches", "puddles"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def keys(d, allowed, context):
    require(isinstance(d, dict), f"{context} 必须是对象")
    extra = d.keys() - set(allowed)
    require(not extra, f"{context} 出现未知字段 {sorted(extra)}")


def number(x):
    return type(x) in (float, int) and math.isfinite(x)


def vector(x, n):
    return isinstance(x, list) and len(x) == n and all(number(v) for v in x)


def patterns(d):
    keys(d, SELECT, "匹配条件")
    for key, value in d.items():
        if isinstance(value, str):
            d[key] = [value]
        require(isinstance(d[key], list) and d[key] and all(isinstance(v, str) and v.strip() for v in d[key]),
                f"{key} 需要非空名称或名称列表")
    return d


def no_duplicates(pairs):
    d = {}
    for key, val in pairs:
        require(key not in d, f"JSON 键重复 {key}")
        d[key] = val
    return d


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=no_duplicates)


def config(path):
    data = read_json(Path(path)) if path else {}
    keys(data, {"version", "scope", "protect", "rules", "assets", "defaults", "expect"}, "项目映射")
    require(data.get("version", 1) == 1, "未知映射版本")
    scope = data.setdefault("scope", {})
    keys(scope, {"bounds_m", "collections", "objects", "rules_only"}, "scope")
    require(isinstance(scope.get("rules_only", False), bool), "rules_only 必须为布尔值")
    for k in ("collections", "objects"):
        if k in scope:
            require(isinstance(scope[k], list) and scope[k] and
                    all(isinstance(x, str) and x.strip() for x in scope[k]), f"scope.{k} 需要非空名称列表")
    if "bounds_m" in scope:
        b = scope["bounds_m"]
        require(vector(b, 6) and all(b[i] < b[i + 3] for i in range(3)), "bounds_m 需要有效的米制范围")
    expect = data.get("expect", {})
    keys(expect, {"frame", "camera", "collection"}, "expect")
    require(all(isinstance(v, int if k == "frame" else str) for k, v in expect.items()), "expect 取值无效")
    patterns(data.setdefault("protect", {}))
    keys(data.get("defaults", {}), NAMES, "defaults")
    require(all(isinstance(v, str) and v for v in data.get("defaults", {}).values()), "defaults 需要材质标识")
    require(isinstance(data.get("assets", {}), dict), "assets 需要对象")
    ids = set()
    require(isinstance(data.get("rules", []), list), "rules 需要数组")
    for rule in data.get("rules", []):
        keys(rule, {"id", "match", "kind", "asset", "mode", "strength", "uv", "effects", "wet_spots_m", "tint"}, "规则")
        name = rule.get("id")
        require(isinstance(name, str) and name and name not in ids, "规则 id 为空或重复")
        ids.add(name)
        require(patterns(rule.get("match", {})), f"{name} 缺少 match")
        require(rule.get("kind") in NAMES, f"{name} 未知类别")
        require(rule.get("mode", "replace") in ("replace", "layer"), f"{name} 未知 mode")
        if "asset" in rule:
            require(isinstance(rule["asset"], str) and rule["asset"], f"{name} asset 无效")
        if "strength" in rule:
            v = rule["strength"]
            require(rule.get("mode") == "layer" and number(v) and 0 < v < 1, f"{name} 叠层强度须在 0 和 1 之间")
        if "tint" in rule:
            require(vector(rule["tint"], 3) and all(0 <= x <= 1 for x in rule["tint"]), f"{name} 颜色无效")
        require(rule.get("uv", "auto") in {"auto", "existing", "box", "cylinder"}, f"{name} 未知 uv")
        fx = rule.get("effects", {})
        keys(fx, EFFECTS, name)
        require(all(number(v) and 0 <= v <= 1 for v in fx.values()), f"{name} 效果强度须为 0 到 1")
        spots = rule.get("wet_spots_m", [])
        require(isinstance(spots, list) and all(vector(p, 4) and p[-1] > 0 for p in spots), f"{name} 积水位置无效")
        require(not spots or fx.get("puddles"), f"{name} 未启用积水")
        require(not fx.get("puddles") or rule["kind"] == "floor", f"{name} 仅地面支持积水")
    return data


def terms(text):
    return set(re.findall("[a-z]+", re.sub("([a-z])([A-Z])", r"\1 \2", text).casefold()))


def votes(name):
    tokens = terms(name)
    words = set(re.findall(r"[\u3400-\u9fff]+", name))
    # A standalone suffix is a useful material hint. Never infer iron from 地铁.
    kinds = {"metal"} if words & {"钢", "铁", "铜", "铝"} else set()
    if "木" in words:
        kinds.add("wood")
    specific = name.replace("木地板", "木材").replace("木墙板", "木材").replace("木墙", "木材")
    return kinds | {kind for kind, (en, zh) in NAMES.items()
                    if tokens.intersection(en.split()) or any(word in specific for word in zh.split())}


def match(pattern_list, values):
    return any(fnmatch.fnmatchcase(s.casefold(), pattern.casefold()) for s in values for pattern in pattern_list)


def decide(data, obj, mat, groups):
    """A protected name wins over all rules. Conflicting rules never rely on list order."""
    values = {"object": [obj], "material": [mat], "collection": groups}
    if any(match(pats, values[k]) for k, pats in data["protect"].items()):
        return None, "protected"
    both = obj + " " + mat
    if (terms(both).intersection(SPECIAL) or any(x in both for x in SKIP_ZH)
            or re.search(r"hand[ _.-]?paint(ed)?\b", both, re.IGNORECASE)):
        return None, "special"
    rules = [r for r in data.get("rules", []) if all(match(pats, values[k]) for k, pats in r["match"].items())]
    if len(rules) > 1:
        return None, "conflicting_rules"
    if rules:
        return rules[0], None
    if data["scope"].get("rules_only"):
        return None, "out_of_scope"
    names = votes(obj) | votes(mat)
    if len(names) != 1:
        return None, "conflicting_names" if names else "unknown"
    return {"id": "auto", "kind": names.pop()}, None
