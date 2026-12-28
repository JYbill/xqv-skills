"""Run with python3 tests/blender/gpu.py on a Blender host with a Cycles GPU."""
from pathlib import Path
import shutil
import subprocess
import tempfile

scripts = Path(__file__).resolve().parents[2] / "skills/blender/scripts"
blender = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
cmd = [blender, "-b", "--factory-startup", "-Y", "--debug-cycles", "-E", "CYCLES",
       "--python-exit-code", "1", "--python-expr",
       'import bpy; s=bpy.context.scene; s.cycles.device="CPU"; s.cycles.samples=1; '
       's.render.resolution_percentage=10; s.cycles.use_denoising=False',
       "-P", scripts / "gpu.py"]

with tempfile.TemporaryDirectory() as tmp:
    render = ["-o", str(Path(tmp) / "test_####"), "-F", "PNG", "-f", "1"]
    blocked = subprocess.run(cmd + render + ["--", "--cycles-device", "CPU"],
                             capture_output=True, text=True)
    assert blocked.returncode and "请移除" in blocked.stdout + blocked.stderr
    assert not list(Path(tmp).glob("*.png"))
    missing = subprocess.run(cmd[:-2] + ["--python-expr",
        'import bpy, runpy, types; configure=runpy.run_path(' + repr(str(cmd[-1])) + ')["configure"]; '
        'configure(bpy.context.scene, types.SimpleNamespace(get_device_types=lambda context: []))'
    ] + render, capture_output=True, text=True)
    assert missing.returncode and "无可用 GPU" in missing.stdout + missing.stderr, missing.stdout + missing.stderr
    assert not list(Path(tmp).glob("*.png"))
    result = subprocess.run(cmd + render, capture_output=True, text=True)
    log = result.stdout + result.stderr
    devices = [line for line in log.splitlines() if "Path tracing on:" in line]
    assert result.returncode == 0 and devices and "Cycles GPU only" in log, log
    assert all("CPU" not in line for line in devices), devices
    assert (Path(tmp) / "test_0001.png").stat().st_size
    print(*devices, sep="\n")
