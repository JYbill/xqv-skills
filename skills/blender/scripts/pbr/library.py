"""Read-only PBR folders. Pick full channel sets and scale only the new images."""
import hashlib
from pathlib import Path
import re

from rules import DEFAULTS, KNOWN, NAMES, keys, number, read_json, require, vector

TYPES = {
    "color": ("diff", "diffuse", "color", "albedo", "basecolor", "base_color"),
    "normal": ("nor_gl", "normal_gl", "normalgl", "normal_opengl", "nor", "normal"),
    "roughness": ("rough", "roughness"),
    "height": ("displacement", "disp", "height", "bump"),
    "metallic": ("metallic", "metalness", "metal"),
}
FORMATS = (".exr", ".tif", ".tiff", ".png", ".jpg", ".jpeg")


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(2**20), b""):
            h.update(chunk)
    return h.hexdigest()


def definition(root, name, spec):
    keys(spec, {"path", "kind", "tile_m", "grain", "maps"}, name)
    folder = Path(spec.get("path", name)).expanduser()
    folder = (root / folder).resolve()
    meta = folder / "material.json"
    record = read_json(meta) if meta.is_file() else {}
    keys(record, {"kind", "tile_m", "grain", "maps"}, name)
    record.update(spec)
    kind, span = KNOWN.get(name, (None, None))
    kind = record.get("kind", kind)
    span = record.get("tile_m", span)
    if number(span):
        span = [span, span]
    if span is not None:
        require(vector(span, 2) and min(span) > 0, f"{name} 需要正数 tile_m 或两条边长")
    if kind is not None:
        require(kind in NAMES, f"{name} 的类别无效")
    grain = record.get("grain", "v" if name == "rough_wood" else "u")
    require(grain in ("u", "v"), f"{name} 木纹方向须为 u 或 v")
    maps = record.get("maps")
    if maps is not None:
        keys(maps, TYPES, name)
        require(all(isinstance(v, str) and v for v in maps.values()), f"{name} 通道需要文件路径")
    return dict(id=name, folder=str(folder), kind=kind, tile_m=span, grain=grain, files=maps)


def channel(path):
    # Ignore packed ARM/ORM, previews and DX normals rather than treating them as GL.
    stem = re.sub(r"[-. ]", "_", path.stem.lower())
    stem = re.sub(r"(?:^|_)(?:[0-9]+k|png|jpg|exr|tif|8bit|16bit)(?=_|$)", "", stem)
    for role, endings in TYPES.items():
        if any(stem == x or stem.endswith("_" + x) for x in endings):
            return role
    return None


def inspect(path, role, cap):
    import OpenImageIO as oiio

    reader = oiio.ImageInput.open(str(path))
    if not reader:
        raise ValueError(f"贴图无法读取 {path}")
    try:
        spec = reader.spec()
        w, h = spec.width, spec.height
        require(min(w, h) > 0 and spec.depth == 1, f"贴图尺寸无效 {path}")
        require(spec.nchannels >= (3 if role in ("normal", "color") else 1), f"通道不足 {path}")
    finally:
        reader.close()
    factor = min(1.0, cap / max(w, h))
    return dict(path=str(path), source=[w, h], size=[max(1, round(x * factor)) for x in (w, h)],
                space="sRGB" if role == "color" else "Non-Color")


def resolve(asset, cap):
    root = Path(asset["folder"])
    if not root.is_dir():
        return "missing_asset"
    if not asset["tile_m"]:
        return "missing_scale"
    if asset["files"] is None:
        files = [(channel(p), p) for folder in (root, root / "textures") if folder.is_dir()
                 for p in sorted(folder.iterdir()) if p.is_file() and p.suffix.lower() in FORMATS]
    else:
        files = [(k, root / v) for k, v in asset["files"].items()]
    maps = {}
    for role, p in files:
        if role is None:
            continue
        p = p.resolve()
        if not p.is_file() or not p.is_relative_to(root) or p.suffix.lower() not in FORMATS:
            return "invalid_path"
        if re.search(r"(?:normal|nor)[_ -]?(?:dx|directx)", p.stem, re.I):
            return "dx_normal"
        info = inspect(p, role, cap)
        choices = maps.setdefault(role, [])
        choices.append(info)
    if not {"color", "roughness", "normal"} <= set(maps):
        return "missing_channels"
    chosen = {}
    for role, options in maps.items():
        # Prefer native size, then the smallest larger size or the largest available.
        def rank(info):
            n = max(info["source"])
            return (n < cap, abs(n - cap), FORMATS.index(Path(info["path"]).suffix.lower()))
        options.sort(key=rank)
        if len(options) > 1 and rank(options[0]) == rank(options[1]):
            return "ambiguous_maps"
        im = options[0]
        im["sha256"] = sha256(Path(im["path"]))
        chosen[role] = im
    asset["maps"] = chosen
    return None


class Catalog:
    def __init__(self, job, data):
        self.cap = int(job["preset"][:-1]) * 1024
        root = Path(job["library"]) / "materials"
        self.items = {}
        roots = [root]
        if job.get("supplements"):
            roots.append(Path(job["supplements"]) / "materials")
        for folder in roots:
            if folder.is_dir():
                for p in sorted(folder.iterdir()):
                    if p.is_dir() and p.name not in self.items and (p.name in KNOWN or (p / "material.json").is_file()):
                        self.items[p.name] = definition(folder, p.name, {})
        for name, spec in data.get("assets", {}).items():
            require(isinstance(spec, dict), f"{name} 材质定义无效")
            require(name and Path(name).name == name and name not in (".", ".."), "材质标识不得包含路径")
            base = Path(job["config"]).parent if "path" in spec else root
            if "path" not in spec and name in self.items:
                spec = {**spec, "path": self.items[name]["folder"]}
            self.items[name] = definition(base, name, spec)
        self.defaults = data.get("defaults", {})
        self.checked = {}

    def lookup(self, rule):
        kind = rule["kind"]
        name = rule.get("asset", self.defaults.get(kind))
        if not name:
            options = [k for k, v in self.items.items() if v["kind"] == kind]
            if DEFAULTS.get(kind) in options:
                name = DEFAULTS[kind]
            elif len(options) == 1:
                name = options[0]
            else:
                return None, "ambiguous_asset" if options else "missing_asset"
        asset = self.items.get(name)
        if not asset:
            return None, "missing_asset"
        if asset["kind"] != kind:
            return None, "category_mismatch"
        if name not in self.checked:
            try:
                self.checked[name] = resolve(asset, self.cap)
            except (ValueError, OSError, RuntimeError) as err:
                asset["detail"] = str(err)
                self.checked[name] = "bad_image"
        return asset, self.checked[name]


def resized(path, info, role, dest):
    """Filter colors in linear light. Raw scalar/vector maps must never get an sRGB curve."""
    import OpenImageIO as oiio

    w, h = info["size"]
    src = oiio.ImageBuf(str(path))
    if role == "color":
        src = oiio.ImageBufAlgo.colorconvert(src, "sRGB", "linear")
    result = oiio.ImageBufAlgo.resize(src, roi=oiio.ROI(0, w, 0, h))
    if role == "color":
        result = oiio.ImageBufAlgo.colorconvert(result, "linear", "sRGB")
    if result.has_error or src.has_error:
        raise RuntimeError(f"{path} 缩放失败 {src.geterror()} {result.geterror()}")
    fmt = {"normal": oiio.HALF, "color": oiio.UINT8}.get(role, oiio.UINT16)
    if not result.write(str(dest), fmt):
        raise RuntimeError(f"{path} 编码失败 {result.geterror()}")
    return dest


class Textures:
    def __init__(self, scratch, output):
        import bpy
        self.images = bpy.data.images
        self.scratch = scratch
        self.output = output
        self.mapped = {}
        self.records = []

    def get(self, asset):
        import bpy
        tag = asset["id"]
        if tag in self.mapped:
            return self.mapped[tag]
        maps = {}
        for role, info in asset["maps"].items():
            path = Path(info["path"])
            if sha256(path) != info["sha256"]:
                raise RuntimeError(f"共享贴图在匹配后发生变化 {path}")
            size = info["size"]
            same = size == info["source"]
            # Reuse an existing packed byte-identical image only at its original size and role.
            im = self.images.get(path.name) if same else None
            reuse = bool(im and im.packed_file and im.colorspace_settings.name == info["space"]
                         and hashlib.sha256(im.packed_file.data).hexdigest() == info["sha256"])
            if not reuse:
                suffix = path.suffix if same else (".exr" if role == "normal" else ".png")
                key = info["sha256"][:10]
                name = f"PBR-{key}-{role}-{max(size)}{suffix}"
                src = path if same else resized(path, info, role, self.scratch / name)
                im = self.images.load(str(src), check_existing=False)
                im.name = name
                im.colorspace_settings.name = info["space"]
                if list(im.size) != size or not im.has_data:
                    raise RuntimeError(f"贴图不可用 {src}")
                im.pack()
                im.filepath_raw = bpy.path.relpath(str(self.output / "textures" / im.name))
                for packed in im.packed_files:
                    packed.filepath = im.filepath_raw
                im.buffers_free()
            maps[role] = im
            self.records.append(dict(asset=tag, role=role, image=im.name, size=size,
                                     space=info["space"], reused=reuse,
                                     sha256=hashlib.sha256(im.packed_file.data).hexdigest()))
        self.mapped[tag] = maps
        return maps
