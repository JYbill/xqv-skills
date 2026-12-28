# 补给箱与转台演示

在技能目录运行以下建模和导出示例。渲染和编码参照[渲染与视频](render.md)。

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

仅制作转台视频时，按[远程渲染](remote-render.md)同步工程、GPU 检查脚本和编码脚本。在 DGX Spark 的 Electerm 前台使用远端绝对路径设置 `launcher`、`src`、`gpu`、`encoder` 和 `out`。以 24 fps 输出第 1 至 96 帧，共 4 秒。第 97 帧与首帧同机位，循环时省略。先检查第 1 帧，再补齐余帧。

```bash
"$launcher" -b --factory-startup -Y "$src" --python-exit-code 1 -P "$gpu" --debug-cycles -o "$out/frames/frame_####" -F PNG -x 1 -f 1
"$launcher" -b --factory-startup -Y "$src" --python-exit-code 1 -P "$gpu" -o "$out/frames/frame_####" -F PNG -x 1 -s 2 -e 96 -j 1 -a
python3 "$encoder" "$out/frames" "$out/case.mp4" --fps 24 --end 96
```

临时目录用于试跑，正式交付改用项目约定的新目录。任何一步失败先查日志，避免把旧产物当成新结果。不要覆盖输入工程。示例脚本拒绝覆盖已有目标。Blender 原生渲染前另查同名帧和合成器输出目录。
