"""Run with python3 tests/blender/check.py, with Blender 5.3 on PATH. No shared assets required."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[1] / "skills" / "blender" / "scripts" / "optimize_materials.py"
BLENDER = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"


def fingerprints(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [root / "Demo.blend", *(root / "assets").rglob("*")] if p.is_file()}


def read(file):
    return json.loads(file.read_text(encoding="utf-8"))


def check(root):
    subprocess.run([BLENDER, "-b", "--factory-startup", "-Y", "--python-exit-code", "1",
                    "-P", HERE / "scene.py", "--", root], check=True)
    source = root / "Demo.blend"
    mapping = root / "rules.json"
    before = fingerprints(root)
    data = {
        "version": 1,
        "scope": {"collections": ["Demo"], "bounds_m": [-4, -4, -3, 4, 4, 3]},
        "assets": {
            "broken": {"kind": "floor", "tile_m": 2},
            "unscaled": {"kind": "wood"},
            "doubled": {"kind": "wall", "tile_m": .9},
            "torn": {"kind": "wood", "tile_m": 1},
            "smooth_concrete_floor": {"kind": "floor", "tile_m": [4, .5]}
        },
        "protect": {"object": "ManualFloor"},
        "rules": [
            {"id": "Damp", "match": {"object": "Deck"}, "kind": "floor",
             "effects": {"wear": .5, "dirt": .5, "scratches": .2, "puddles": .85}, "wet_spots_m": [[0, 0, 1, .7]]},
            {"id": "X", "match": {"object": "Cross"}, "kind": "wall"},
            {"id": "Y", "match": {"object": "Cr?ss"}, "kind": "floor"},
            {"id": "A", "match": {"object": "Missing"}, "kind": "floor", "asset": "broken"},
            {"id": "B", "match": {"object": "UnknownScale"}, "kind": "wood", "asset": "unscaled"},
            {"id": "C", "match": {"object": "Torn"}, "kind": "wood", "asset": "torn"},
            {"id": "D", "match": {"object": "Duplicate"}, "kind": "wall", "asset": "doubled"},
            {"id": "Overlay", "match": {"object": "Old finish", "material": "Old"}, "mode": "layer", "kind": "floor"},
            {"id": "Manual", "match": {"object": "ManualFloor"}, "kind": "floor"},
        ]
    }
    mapping.write_text(json.dumps(data), encoding="utf-8")

    def run(dst, *args, src=source, ok=True, config=mapping):
        cmd = [sys.executable, "-B", SCRIPT, src, "--blender", BLENDER, "--assets", root / "assets",
               "--out", root / dst, *args]
        if config:
            cmd += ["--map", config]
        p = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if (p.returncode == 0) != ok:
            raise AssertionError((cmd, p.stdout))
        if ok:
            return read(root / dst / "plan.json")

    preview = run("preview", "--preset", "2k")
    assert not list((root / "preview").glob("*.blend*"))
    assert all((root / "preview" / f).exists() for f in ["matched.csv", "skipped.csv", "plan.json"])
    matched = {row["object"]: row for row in preview["matches"]}
    skipped = {(row["object"], row["slot"]): row["reason"] for row in preview["skipped"]}
    print("Matched", sorted(matched), "Skipped", skipped, flush=True)
    assert set(matched) == {"Wall.003", "一块木板", "Deck", "Object.024", "Plank", "Old finish", "木地板", "门扇_木", "门框_钢"}
    assert matched["木地板"]["kind"] == "wood" and matched["门框_钢"]["kind"] == "metal"
    assert matched["Object.024"]["uv"] == "cylinder"
    assert max(abs(v-512) for v in matched["Deck"]["density"]["texels_per_m"]) < .001, matched["Deck"]
    assert matched["一块木板"]["uv_layer"] == "PBR metres 1"
    assert matched["Old finish"]["mode"] == "layer"
    assert "Wall.100" not in matched and "Wall.009" not in matched
    assert skipped["一块木板", 1] == "special"
    for item, code in [("Large floor", "conflicting_names"), ("Glass floor", "special"),
                       ("墙面_涂鸦", "special"), ("floor_stain", "special"), ("地坪_积水", "special"), ("钢板_双属", "cross_collection"),
                       ("No ID", "unknown"), ("Cross", "conflicting_rules"), ("Metal Beam", "authored"),
                       ("ManualFloor", "protected"), ("Manual Metal", "authored"), ("Detail Metal", "complex"),
                       ("Missing", "missing_channels"), ("Duplicate", "ambiguous_maps"), ("Torn", "bad_image"),
                       ("UnknownScale", "missing_scale"), ("远墙", "partial")]:
        assert skipped[item, 0] == code, item
    run("preview", "--apply", ok=False)
    run("overreach", "--apply", ok=False, config=None)
    run("assets/foreign", ok=False)
    assert not (root / "assets/foreign").exists()
    copy = run("save", "--apply", "--preset", "2K")
    assert [{k: v for k, v in r.items() if k != "result"} for r in copy["matches"]] == preview["matches"]
    assert copy["skipped"] == preview["skipped"]
    assert not read(root / "save/images.json")["missing"]
    assert read(root / "save/verified.json")["verified_slots"] == len(matched)
    target = root / "save/Demo-2K.blend"
    repeat = run("repeat", "--apply", "--preset", "2K", src=target)
    assert repeat["matched_slots"] == 0 and not list((root / "repeat").glob("*.blend*"))
    assert fingerprints(root) == before
    print("PASS", copy["matched_slots"], "matched,", copy["skipped_slots"], "skipped, original unchanged.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="PBR demo ") as temp:
        check(Path(temp))
