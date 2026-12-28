# 局域网远程渲染

遵守[渲染限制](../SKILL.md#渲染限制)。仅同步本次出图需要的工程和依赖。

## 确认目标与同步范围

- 核对授权主机、账号、工程版本、相机和帧号。每次使用 Electerm 前完整读取最新的 `~/.agents/skills/electerm/SKILL.md`，按其要求核对 DGX Spark 标签，在可见的前台终端执行命令。凭据不放进命令、日志或工程。
- 本机默认工程在 `~/workspace/blender/projects/<工程名>/`。远端以用户指定的根目录为准，按需使用 `runtime/launchBlender` 和 `projects/<工程名>/`。先核对实际路径、权限、磁盘余量和已有产物，只创建本次用到的目录。工程副本、依赖和临时脚本放在远端项目下独立的任务目录，登记本次新增路径。复用已有文件时不将其列为临时文件。
- 可用 Electerm SFTP 传输，反复同步时优先在 Electerm 可见终端使用 rsync 增量传输。保留相对路径，不删除远端独有文件。远端已有独立修改时先比较，避免覆盖。按文件清单核对大小和 SHA-256，另将本技能的 `scripts/gpu.py` 同步到远端任务临时目录并核对内容。
- 尽量对齐两端 Blender 版本。旧版读取新版工程出现警告时，不回存源文件。核对相机、链接库、打包贴图、字体、插件、模拟缓存、序列编辑器和合成器独立输出路径。把渲染、合成和编码输出限制在任务目录，避免写入旧版本或共享目录。区分历史引用和实际缺失的资源。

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

## 回传与清理

- 通过 Electerm 将验收图和成片回传到本机当前工程的版本目录。优先沿用项目约定，否则图片放 `views/`，视频放 `videos/`。例如北港七号库使用 `Northport7-A/V9-Lighting/views/` 和同级 `videos/`。仅用于编码的中间帧留在远端，用户要求交付序列时一并回传。
- 先写临时文件，逐项比对两端大小和 SHA-256。校验通过再使用正式文件名，不覆盖已有成果。按[画面验收](render.md#画面验收)或[视频核验](render.md#合成与核验)打开本机文件检查。约定由用户验收时等用户确认。
- 任务中断、回传或验收失败时保留可续用的工程、帧、输出和排错日志，记录路径和进度。恢复前先核对已有结果，避免重复渲染。
- 仅在全部交付物回传校验和验收通过、确认无需续渲、排错或回滚后，按[临时文件与备份](../SKILL.md#临时文件与备份)逐项清理登记的远端临时文件，包括工程副本、依赖副本、脚本、中间帧和已回传的输出副本。复查残留，不清空项目目录或共享库。
- 报告本机交付路径、远端清理结果和保留原因。列明实际设备、相机、帧号、分辨率、采样、贴图上限和降噪方式。区分 Cycles 计算时间、Blender 渲染与保存时间、进程总耗时和传输耗时。对比设备时统一工程、版本和画质，否则只报告各自耗时。
