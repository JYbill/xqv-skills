# 局域网远程渲染

本机编辑，默认通过 Electerm 在 DGX Spark 上运行 Blender CLI 出图，取回结果后再验收。单机提交无需安装远程插件。沿用[渲染与视频](render.md)的 GPU、续渲和画面检查要求。远端环境不可用时，说明阻碍，不擅自改到其他机器或 CPU。

## 确认目标与同步范围

- 核对授权主机、账号、工程版本、相机和帧号。每次使用 Electerm 前完整读取最新的 `~/.agents/skills/electerm/SKILL.md`，按其要求核对 DGX Spark 标签，在可见的前台终端执行命令。凭据不放进命令、日志或工程。
- 本机默认工程在 `~/workspace/blender/projects/<工程名>/`。远端以用户指定的根目录为准，按需使用 `runtime/launchBlender` 和 `projects/<工程名>/`。先核对实际路径、权限、磁盘余量和已有产物，只创建本次用到的目录。
- 可用 Electerm SFTP 传输，反复同步时优先在 Electerm 可见终端使用 rsync 增量传输。保留相对路径，不删除远端独有文件。远端已有独立修改时先比较，避免覆盖。按文件清单核对大小和 SHA-256，另将本技能的 `scripts/gpu.py` 同步到远端任务临时目录并核对内容。
- 尽量对齐两端 Blender 版本。旧版读取新版工程出现警告时，不回存源文件。核对相机、链接库、打包贴图、字体、插件、模拟缓存、序列编辑器和合成器独立输出路径。区分历史引用和实际缺失的资源。

## 在 DGX Spark 上启动

用 `uname -m` 核对 CPU 架构。Linux aarch64 需要匹配的 ARM64 构建。用 `nvidia-smi` 确认驱动和设备，再从工程目录用启动脚本的绝对路径执行 `--version`。版本可读后仍要验证真实出图。安装软件和更改系统配置按本次授权范围执行。

部分社区包的 `launchBlender` 没有传递参数。仅当目录结构匹配且需要修复时，保留原件，在同级脚本中定位 `libExt` 和 `bin/blender`，无需全局修改环境或重新编译。

```bash
#!/usr/bin/env bash
set -eu
base=$(dirname -- "$(realpath -- "$0")")
export LD_LIBRARY_PATH="$base/libExt${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec "$base/bin/blender" "$@"
```

## 试渲一帧

首次部署先用默认场景验证设备。真实工程沿用已确认的场景设置。以下示例在远端 Bash 中执行，四个变量分别是启动脚本、工程、GPU 检查脚本的远端绝对路径和已核对的帧号。确认当前场景使用 Cycles 后执行，保留原引擎，不叠加 `--cycles-device`。

```bash
(
  set -euo pipefail
  test -x "${launcher:?}" && test -f "${src:?}" && test -f "${gpu:?}" || exit 1
  : "${frame:?}"
  out=$(mktemp -d "$(dirname -- "$src")/render.XXXXXXXX")
  echo "$out"
  time "$launcher" -b --factory-startup -Y "$src" --debug-cycles \
    --python-exit-code 1 -P "$gpu" -o "$out/frame_####" -F PNG -x 1 -f "$frame" \
    2>&1 | tee "$out/render.log"
)
```

需要切换场景时在加载工程后、运行 GPU 检查前指定 `-S`。长任务保留前台进度和日志，连接超时先查原进程、日志、输出，避免重复提交。

## 共用 GPU 与降噪排查

- 渲染前和渲染中定期读取 `free -h`、`vmstat 2 3` 和 `nvidia-smi`。重点看可用内存、换入换出趋势、GPU 利用率和其他进程。统一内存只算一次。模型空闲也会占内存，同时推理还会争用算力。没有连续采样就不报利用率峰值。未经授权不要停模型服务。
- 若换出持续增长、可用内存快速下降，先暂停后续帧，必要时停止本次试渲。仅降低画面分辨率可能无法缓解加载贴图的压力。允许降低试渲精度时，可在临时副本或进程内按比例缩小大贴图，再验证单帧。保留原始贴图，不将预览冒充正式画质。
- 先看 `Path tracing on:` 确认实际设备，再看降噪和合成。实测某 Linux ARM64 构建出现 `Failed to create OIDN CPU device` 后仍写出 PNG 并返回 0。此时路径追踪可能仍在 GPU 上。确认 OptiX 可用且允许更换降噪器后，在 `-P "$gpu"` 后、触发渲染前加入 `--python-expr 'import bpy; bpy.context.scene.cycles.denoiser="OPTIX"'`，使用新输出目录复验同一帧。保留原有降噪开关。

## 回传与报告

取回实际成图并核对校验值，解码检查尺寸、构图、材质、反射、噪点和缺图。报告远端输出位置、实际设备、相机与帧号、分辨率、采样、贴图上限和降噪方式。区分 Cycles 计算时间、Blender 渲染与保存时间、含加载和预处理的进程总耗时，传输另计。比较两台机器时统一工程、版本和画质条件，条件不同时只报告各自耗时。验收后清理本次临时脚本，保留交付物和必要的排错日志。
