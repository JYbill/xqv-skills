# 渲染与视频

沿用入口中的 `src` 和 `out`。先用场景检查命令确认活动相机、起止帧和实际帧率。多场景工程在文件名后加 `-S '场景名'`。没有相机时先布置相机并设置 `scene.camera`。检查贴图、模拟缓存、合成器和视频序列编辑器是否影响结果。合成器的 File Output 节点可能写入独立路径，渲染前确认写入位置。

## 低成本预览

以下用 Cycles 以原尺寸的 50% 和每像素 4 个采样检查构图。修改只在当前进程生效。保留原引擎时去掉 `-E CYCLES` 和采样赋值。避免用预览画质判断最终噪点。

```bash
blender -b --factory-startup -Y "$src" -E CYCLES --python-exit-code 1 \
  --python-expr 'import bpy; s=bpy.context.scene; s.render.resolution_percentage=50; s.cycles.samples=4' \
  -o "$out/preview_####" -F PNG -x 1 -f 1,25,49,73
```

画面全黑先检查活动相机、照明、物体能否参与渲染和相机裁剪范围。构图正确但颜色不对时核对色彩管理、贴图色彩空间和合成节点。显存不足可先缩小贴图、减少细分或切换 CPU。可用引擎和设备取决于本机构建，先试一帧。

## 透明道具图标

```bash
blender -b --factory-startup -Y "$src" -F PNG --python-exit-code 1 \
  --python-expr 'import bpy; r=bpy.context.scene.render; r.film_transparent=True; r.image_settings.color_mode="RGBA"; r.resolution_x=r.resolution_y=512; r.resolution_percentage=100' \
  -o "$out/icon_####" -x 1 -f 1
```

透明背景仍会保留场景中的地面几何体。检查 Alpha 通道和边缘。需要透明度时交付 RGBA PNG 或序列，普通 H.264 MP4 无法保留 Alpha。

## 动画、续渲和缺帧

长任务先输出独立 PNG，便于补帧和重复编码。正式渲染固定分辨率、色彩管理、采样和相机。示例 1 至 96 帧包含两端，24 fps 共 4 秒。第 97 帧与第 1 帧同一机位，循环时不输出第 97 帧。实际帧率是 `fps / fps_base`，例如 30000/1001 应保留分数。

```bash
# 只补缺失的帧，下例假定第 8、13 至 16 帧缺失
blender -b --factory-startup -Y "$src" -o "$out/frames/frame_####" -F PNG -x 1 -f 8,13..16

# 从第 49 帧续渲至 96 帧。确认这个范围没有需要保留的帧
blender -b --factory-startup -Y "$src" -o "$out/frames/frame_####" -F PNG -x 1 -s 49 -e 96 -j 1 -a
```

物理模拟先烘焙并检查缓存后再跳帧。参数、素材或工程改变后换新目录，避免混用两次输出。`-j 1` 表示逐帧渲染，跳帧预览不能当成连续序列直接交给编码脚本。

## 合成与核验

[encode.py](../scripts/encode.py) 接收非负起始帧、包含末帧的范围和帧率。文件名格式为 `frame_0001.png`。先检查缺帧和空文件，再调用 FFmpeg，最后用 ffprobe 核对帧数与帧率。输入应为同尺寸、已确定背景的普通 SDR 图片。奇数宽高会向右或向下补齐至偶数。默认输出无声 MP4，不会带入工程音轨。

```bash
python3 scripts/encode.py "$out/frames" "$out/turntable.mp4" --start 1 --end 96 --fps 24 --crf 18
```

手动处理其他命名方式时可改下面的模板。输入帧率放在 `-i` 前，`-frames:v` 是帧数。原生命令遇到断号可能提前结束，必须核对输出。以下假设宽高都是偶数。

```bash
ffmpeg -n -framerate 24 -start_number 1 -i "$out/frames/frame_%04d.png" \
  -frames:v 96 -an -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart "$out/manual.mp4"
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,avg_frame_rate,nb_frames,duration -of json "$out/manual.mp4"
```

抽看开头、中间、结尾和循环接缝，确认没有裁切、闪烁、重复停顿或意外变速。编码失败后先检查部分输出，重试用新文件名。

参考 [Blender 后台渲染](https://docs.blender.org/manual/en/latest/advanced/command_line/render.html) 和 [FFmpeg image2](https://ffmpeg.org/ffmpeg-formats.html#image2)。
