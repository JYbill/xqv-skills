#!/usr/bin/env python3
"""Preview local material matches, or write and independently reopen a new .blend."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

WORKER = Path(__file__).resolve().parent / "pbr" / "worker.py"
DEFAULT_LIBRARY = Path("~/workspace/blender/assets").expanduser().resolve()
sys.dont_write_bytecode = True
sys.path.insert(0, str(WORKER.parent))
from library import Catalog, sha256
from rules import config, require


def absolute(path):
    return Path(path).expanduser().resolve()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=absolute, help="输入 .blend")
    parser.add_argument("--map", type=absolute, help="项目映射 JSON")
    parser.add_argument("--assets", type=absolute, default=DEFAULT_LIBRARY,
                        help="共享库根目录，材质放在 materials/ 下")
    parser.add_argument("--supplements", type=absolute, help="补充库根目录。共享库有同名资产时优先用共享库")
    parser.add_argument("--out", type=absolute, help="新的输出目录。省略时在当前目录自动创建")
    parser.add_argument("--preset", type=str.upper, choices=["2K", "4K", "8K"], default="4K")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="另存副本并重新打开核对")
    mode.add_argument("--preview", action="store_true", help="只写匹配和跳过清单，默认行为")
    area = parser.add_mutually_exclusive_group()
    area.add_argument("--collection", action="append", default=[], help="限定到集合及子集合，可重复")
    area.add_argument("--all", action="store_true", help="允许处理整个场景，仍遵循项目范围")
    parser.add_argument("--blender", default=os.getenv("BLENDER_BIN") or shutil.which("blender")
                        or "/Applications/Blender.app/Contents/MacOS/Blender")
    args = parser.parse_args()
    source = args.source
    if not source.is_file() or source.suffix.lower() != ".blend":
        parser.error("输入必须是已有的 .blend 文件")
    if args.map and not args.map.is_file():
        parser.error("找不到映射文件")
    if not args.assets.is_dir():
        parser.error("找不到共享库，请检查 --assets")
    if args.supplements and not args.supplements.is_dir():
        parser.error("找不到补充库")
    fallback = DEFAULT_LIBRARY.parent / "supplements"
    if not args.supplements and args.assets == DEFAULT_LIBRARY and fallback.is_dir():
        args.supplements = fallback.resolve()
    job = dict(source=str(source), library=str(args.assets), config=str(args.map) if args.map else None,
               supplements=str(args.supplements) if args.supplements else None,
               preset=args.preset, collections=args.collection, all=args.all)
    action = "apply" if args.apply else "preview"
    parent = args.out.parent if args.out else Path.cwd().resolve()
    try:
        data = config(args.map)
        if args.apply:
            require(set(data["scope"]) & {"bounds_m", "collections", "objects"} or args.collection or args.all,
                    "请用 --collection 或映射文件中的 scope 指定范围。全场处理需显式 --all")
        inputs = [args.assets, args.supplements]
        inputs.extend(Path(v["folder"]) for v in Catalog(job, data).items.values())
        require(not any((args.out or parent).is_relative_to(p) for p in inputs if p),
                "输出目录必须在共享库和素材目录之外")
        if args.map:
            job["map_sha256"] = sha256(args.map)
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    if args.out and args.out.exists():
        parser.error(f"拒绝覆盖已有路径 {args.out}")
    parent.mkdir(parents=True, exist_ok=True)
    if args.out:
        out = args.out
        out.mkdir()
    else:
        out = Path(tempfile.mkdtemp(prefix=f"{source.stem}-{args.preset}-{action}-", dir=parent))
    print(f"{action} · {out}", flush=True)
    target = out / f"{source.stem}-{args.preset}.blend"
    # Independent Blender processes. Keep the eventual .blend in its final directory
    # throughout, so relative paths never depend on a temporary parent.
    job.update(output=str(target), input_sha256=sha256(source))

    def run(file, step):
        command = [args.blender, "-b", "--factory-startup", "-t", "6", "-Y", str(file),
                   "--python-exit-code", "1", "-P", str(WORKER), "--", step,
                   json.dumps(job, ensure_ascii=False)]
        subprocess.run(command, check=True)

    try:
        run(source, action)
        plan = json.loads((out / "plan.json").read_text(encoding="utf-8"))
        if args.apply and plan["matched_slots"]:
            require(target.is_file(), "缺少输出工程")
            run(target, "verify")
            require((out / "verified.json").is_file(), "缺少回读检查")
        else:
            require(not target.exists(), "预览或未命中时不应生成工程")
        if sha256(source) != job["input_sha256"]:
            raise RuntimeError("原工程校验值发生变化，不能确认本次结果")
        if args.apply and target.exists():
            print(f"已回读验证 {target}")
        else:
            print(f"未生成工程，见 {out / 'plan.json'}")
    except (OSError, subprocess.CalledProcessError, RuntimeError, ValueError) as error:
        if target.is_file():
            target.rename(out / (target.name + ".unverified"))
        print(f"未通过，请检查 {out}。{error if not isinstance(error, subprocess.CalledProcessError) else 'Blender 执行失败'}",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
