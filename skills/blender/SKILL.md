---
name: blender
description: 使用 Blender CLI 和 bpy 在后台按参考图或设计要求精细建模、管理和复用本地材质与模型、检查 .blend 场景、导出游戏资产、渲染单帧或动画，并用 FFmpeg 将 PNG 序列合成视频。适用于游戏道具、模型转台、批量渲染与补帧，无需 MCP。
---

# Blender 命令行开发

先区分交付物。可编辑工程保留修改器和材质，游戏模型只带运行时需要的对象，展示视频使用独立的相机和灯光。已有工程沿用项目单位、帧率和渲染设置。

- 新建模型或修改造型前，必读[建模与看图验收](references/modeling.md)。基础体可搭草模，精细成品按真实结构分件，连续表面不能靠堆叠基础体拼出。分阶段打开多角度渲染和局部特写，对照参考图与标注修正后复渲。
- 制作游戏资产、检查三角面数、导出 GLB、处理骨骼或批量转换时，读[游戏资产](references/game.md)。
- 渲染已有场景、制作图标、调整画质、续渲或编码时，读[渲染与视频](references/render.md)。

## 共享资产库

默认工作区为 `~/workspace/blender/`。只将 `assets/` 注册为 Blender 用户级资产库。未指定工程位置时，新工程放在 `projects/<项目名>/`，通用脚本放在 `scripts/`。已有工程沿用原目录。

- 添加资产时先遵循用户指定和项目已有约定，再按需检索共享库的 `materials/`（PBR 材质）、`models/`（模型）、`hdris/`（环境光照）和 `decals/`（贴花）。优先复用符合参考图、尺寸和用途的资产，缺少合适素材时再制作或获取。
- 后台脚本用 `Path("~/workspace/blender/assets").expanduser()` 定位共享库。按需从 `.blend` 追加材质或模型，独立贴图按文件加载。项目专用修改保存在工程内，保留共享原件。
- 新增共享材质时保留配套贴图和相对路径，将供资产浏览器使用的材质在 `.blend` 中标记为资产。按真实尺寸设置纹理比例，重新打开工程检查贴图是否缺失，并在目标视角核对材质效果。

## 简单道具演示

以下命令使用 Bash 或 Zsh，在本技能目录执行。其他工作目录可把 `scripts/` 换成相对本文件解析出的绝对路径。用 `blender --version` 和 `blender --help` 核对当前环境。macOS 没有全局命令时可调用 `/Applications/Blender.app/Contents/MacOS/Blender`。仅合成视频需要系统 Python 3、带 libx264 的 FFmpeg 和 ffprobe。

`scripts/prop.py` 仅演示方形补给箱、静态导出和四秒循环展示。不要把 `box` 当作通用建模模板。处理其他模型时，将 `src` 指向自己的工程，使用新的输出目录和实际集合名，跳过补给箱生成命令。

```bash
out=$(mktemp -d) || exit 1
src="$out/case.blend"
echo "$out"
blender -b --factory-startup -Y --python-exit-code 1 -P scripts/prop.py -- "$src"

# 检查工程。第二条仅导出 Prop 集合
blender -b --factory-startup -Y "$src" --python-exit-code 1 -P scripts/asset.py
blender -b --factory-startup -Y "$src" --python-exit-code 1 -P scripts/asset.py -- --collection Prop --glb "$out/case.glb"

# 先检查构图，满意后再渲染全部帧
blender -b --factory-startup -Y "$src" -o "$out/check_####" -F PNG -x 1 -f 1
blender -b --factory-startup -Y "$src" -o "$out/frames/frame_####" -F PNG -x 1 -s 1 -e 96 -j 1 -a
python3 scripts/encode.py "$out/frames" "$out/case.mp4" --fps 24 --end 96
```

临时目录用于试跑，正式交付改用项目约定的新目录。任何一步失败先查日志，避免把旧产物当成新结果。不要覆盖输入工程。脚本拒绝覆盖已有目标，但 Blender 原生渲染可能覆盖同名帧。

## 命令约定

- 参数按出现顺序执行。先指定后台模式和启动选项，再加载工程，再设场景、输出与帧范围，最后用 `-f` 或 `-a` 触发渲染。`//` 相对已保存的工程，跨目录处理优先用绝对路径。
- `-Y` 禁用自动运行嵌入脚本，不能隔离显式执行的 Python。只执行已检查的脚本。工程依赖驱动表达式或插件时，先核对信任来源与依赖，避免把缺失效果误判为模型错误。
- `bpy` 脚本用 Blender 的 `-P` 运行，前置 `--python-exit-code 1` 让未捕获异常返回失败。`--` 后的参数交给脚本。后台没有可依赖的视口，优先使用数据 API。
- 验收时说明实际检查了哪些产物。模型回读、目标引擎运行、视频帧数和画面检查分别验证，不相互替代。

命令依据见 [Blender CLI](https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html)。示例在 Blender 5.3.1 验证，其他版本先检查本地帮助和操作符参数。
