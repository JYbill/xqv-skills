---
name: blender
description: 使用 Blender CLI 和 bpy 精细建模、检查 .blend、批量匹配本地 PBR 材质、按真实尺寸校准 UV 和纹理密度、评估游戏资产开销、导出游戏资产、默认通过 Electerm 在 DGX Spark 上用 GPU 渲染单帧或动画，并用 FFmpeg 将 PNG 序列合成视频。适用于地图材质优化与预览、游戏道具、模型转台、批量渲染与补帧，本机可编辑和检查工程。
---

# Blender 命令行开发

先区分交付物。可编辑工程保留修改器和材质，游戏模型只带运行时需要的对象，展示视频使用独立的相机和灯光。已有工程沿用项目单位、帧率和渲染设置。

- 新建或修改模型前，必读[建模与看图验收](references/modeling.md)。基础体可搭草模，精细成品按真实结构分件，连续表面不能靠堆叠基础体拼出。分阶段打开多角度渲染和局部特写，对照参考图与标注修正后复渲。
- 批量识别表面、替换低清材质、校准 UV 或选择 2K / 4K / 8K 档位时，读[批量材质优化](references/materials.md)，使用 `scripts/optimize_materials.py`。优先复用项目映射，先预览命中与跳过项，再在获准范围内另存、回读并做同机位对比。用户要求先审样板时，只改样板区域，获准后再推广。
- 制作游戏资产、检查三角面数、评估地图性能、导出 GLB、处理骨骼或批量转换时，读[游戏资产](references/game.md)。
- 试渲、正式渲染、制作图标、调整画质、续渲或编码时，读[渲染与视频](references/render.md)。
- 需要出图时先读[远程渲染](references/remote-render.md)。默认通过 Electerm 在 DGX Spark 上渲染，无需用户另行指定。预览试渲、建模验收、材质对比、正式出图和动画补帧都遵守此规则。

## 渲染设备

本机可建模、编辑、检查依赖和查看成图。仅在需要渲染时同步本次工程及必要依赖。除非用户明确指定本次在本机渲染，否则不得在本机启动渲染。Electerm、DGX Spark 或远端 GPU 不可用时，暂停出图，说明阻碍，继续不依赖渲染的工作。

试渲、单帧、动画和续渲默认只用 GPU。即使工程保存为 CPU 或使用 `--factory-startup`，也要在加载工程、选定场景和引擎后，按[渲染与视频](references/render.md)运行 `scripts/gpu.py`。自写渲染脚本遵守同一要求。不要自动切换到 CPU 或启用 CPU 与 GPU 混合渲染。

GPU 不可用、报错、停滞或日志显示 CPU 路径追踪时，暂停后续渲染，先查渲染主机的内存压力和实际 GPU 后端（Mac 查 Metal，NVIDIA 查 OptiX 或 CUDA）。说明排查结果和影响，只有用户明确确认本次任务可用 CPU 后才能切换。超时、重试失败或用户未回复都不代表同意。

## 复用、重试与交付

- 接手或续做时先核对当前工程、已有产物和最近的校验结果。输入、依赖和相关设置未变且结果有效时沿用已有结论，只复查改动影响的部分。只查看现有效果时直接打开对应图片。
- 材质匹配、UV 校准、贴图检查和同机位对比优先复用项目或技能中已有的脚本与映射。先确认当前安装版本支持所需操作，缺少能力时只补缺失部分。
- 同一问题连续两次尝试仍未解决，暂停重复操作。对照日志和最近一次正常结果，选一个可疑因素，用最小场景、单帧或局部对比验证。确认修正有效后再恢复批处理或完整渲染。仍有阻碍时保留复现所需的最少文件，继续不受影响的工作。
- 按用户要求交付。建模默认提供可编辑工程和关键效果图，简述验证结果与限制。仅在用户要求或验收确实需要时另做 HTML 对比页、诊断报告或整套归档。

## 共享资产库

默认工作区为 `~/workspace/blender/`。只将 `assets/` 注册为 Blender 用户级资产库。未指定工程位置时，新工程放在 `projects/<项目名>/`，通用脚本放在 `scripts/`。已有工程沿用原目录。

- 添加资产时先遵循用户指定和项目已有约定，再按需检索共享库的 `materials/`（PBR 材质）、`models/`（模型）、`hdris/`（环境光照）和 `decals/`（贴花）。优先复用符合参考图、尺寸和用途的资产，缺少合适素材时再制作或获取。
- 后台脚本用 `Path("~/workspace/blender/assets").expanduser()` 定位共享库。按需从 `.blend` 追加材质或模型，独立贴图按文件加载。项目专用修改保存在工程内，保留共享原件。
- 新增共享材质时保留配套贴图和相对路径，将供资产浏览器使用的材质在 `.blend` 中标记为资产。按真实尺寸设置纹理比例，重新打开工程检查贴图是否缺失，并在目标视角核对材质效果。

## 临时文件与备份

- 临时产物与正式交付分开存放，记录本次创建的文件和目录。试渲图、中间帧、临时脚本、缓存、无用副本和备份（含 `.blend1`、`.blend2`）用完即清理，结束前复查残留。
- 删除前确认文件由本次任务生成，且不再用于运行、续渲、排错、回滚或验收。工程副本和备份在正式工程重新打开、外部依赖核对无误后再清理。仅用于编码的帧序列在成片验收后清理。
- 保留输入原件、共享资产、交付物及其依赖、用户要求保留的内容。按记录逐项清理，不按后缀或目录名称批量删除。仍需保留的临时文件在交付时说明位置和原因。

## 简单道具演示

以下命令使用 Bash 或 Zsh，在本技能目录执行。其他工作目录可把 `scripts/` 换成相对本文件解析出的绝对路径。首次使用或更换环境时用 `blender --version` 核对版本，参数有疑问再查 `blender --help`。macOS 没有全局命令时可调用 `/Applications/Blender.app/Contents/MacOS/Blender`。合成视频需要系统 Python 3、带 libx264 的 FFmpeg 和 ffprobe。批量材质优化使用系统 Python 3 启动 Blender。

`scripts/prop.py` 仅演示方形补给箱、静态导出和四秒循环展示。不要把 `box` 当作通用建模模板。处理其他模型时，将 `src` 指向自己的工程，使用新的输出目录和实际集合名，跳过补给箱生成命令。

```bash
out=$(mktemp -d) || exit 1
src="$out/case.blend"
echo "$out"
blender -b --factory-startup -Y --python-exit-code 1 -P scripts/prop.py -- "$src"

# 检查工程。第二条仅导出 Prop 集合
blender -b --factory-startup -Y "$src" --python-exit-code 1 -P scripts/asset.py
blender -b --factory-startup -Y "$src" --python-exit-code 1 -P scripts/asset.py -- --collection Prop --glb "$out/case.glb"
```

仅制作转台视频时，按[远程渲染](references/remote-render.md)同步工程、GPU 检查脚本和编码脚本。在 DGX Spark 的 Electerm 前台使用远端绝对路径设置 `launcher`、`src`、`gpu`、`encoder` 和 `out`。先检查第 1 帧，再补齐余帧。

```bash
"$launcher" -b --factory-startup -Y "$src" --python-exit-code 1 -P "$gpu" -o "$out/frames/frame_####" -F PNG -x 1 -f 1
"$launcher" -b --factory-startup -Y "$src" --python-exit-code 1 -P "$gpu" -o "$out/frames/frame_####" -F PNG -x 1 -s 2 -e 96 -j 1 -a
python3 "$encoder" "$out/frames" "$out/case.mp4" --fps 24 --end 96
```

临时目录用于试跑，正式交付改用项目约定的新目录。任何一步失败先查日志，避免把旧产物当成新结果。不要覆盖输入工程。示例脚本拒绝覆盖已有目标。Blender 原生渲染前另查同名帧和合成器输出目录。

## 命令约定

- 参数按出现顺序执行。先指定后台模式和启动选项，再加载工程，再设场景、输出与帧范围，最后用 `-f` 或 `-a` 触发渲染。`//` 相对已保存的工程，跨目录处理优先用绝对路径。
- `-Y` 禁用自动运行嵌入脚本，不能隔离显式执行的 Python。只执行已检查的脚本。工程依赖驱动表达式或插件时，先核对信任来源与依赖，避免把缺失效果误判为模型错误。
- `bpy` 脚本用 Blender 的 `-P` 运行，前置 `--python-exit-code 1` 让未捕获异常返回失败。`--` 后的参数交给脚本。后台没有可依赖的视口，优先使用数据 API。
- 验收时说明实际检查了哪些产物。模型回读、目标引擎运行、视频帧数和画面检查分别验证，不相互替代。

命令依据见 [Blender CLI](https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html)。本机核验版本为 Blender 5.3.1。其他版本以实际命令帮助和操作符参数为准。
