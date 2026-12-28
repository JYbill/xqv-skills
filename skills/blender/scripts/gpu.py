"""Run after loading the scene and before rendering. Never select a CPU fallback."""
import sys

import bpy


def configure(scene, prefs):
    if scene.render.engine != "CYCLES":
        if scene.render.engine == "BLENDER_EEVEE":
            return
        raise RuntimeError("无法确认当前引擎使用 GPU，已停止渲染")
    available = {item[0] for item in prefs.get_device_types(bpy.context)}
    backends = ("METAL",) if sys.platform == "darwin" else ("OPTIX", "CUDA", "HIP", "ONEAPI")
    for backend in backends:
        if backend not in available:
            continue
        devices = prefs.get_devices_for_type(backend)
        names = [d.name for d in devices if d.type == backend]
        if not names:
            continue
        prefs.compute_device_type = backend
        for device in devices:
            device.use = device.type == backend
        scene.cycles.device = "GPU"
        if not prefs.has_active_device():
            break
        print(f"Cycles GPU only ({backend}): {', '.join(names)}", flush=True)
        return
    raise RuntimeError("无可用 GPU，已停止渲染。先检查内存和 GPU 后端（Mac 用 Metal），切换 CPU 须经用户确认")


if __name__ == "__main__":
    if any(arg.split("=")[0] == "--cycles-device" for arg in sys.argv):
        raise RuntimeError("请移除 --cycles-device，避免覆盖 GPU 设置")
    configure(bpy.context.scene, bpy.context.preferences.addons["cycles"].preferences)
