# 渲染与视频

默认按[远程渲染](remote-render.md)通过 Electerm 在 DGX Spark 上执行以下渲染命令。将 `launcher` 设为远端 Blender 启动脚本或可执行文件的绝对路径，`src` 设为远端工程路径，`out` 设为本次输出目录。先用场景检查命令确认活动相机、起止帧和实际帧率。多场景工程在文件名后加 `-S '场景名'`。没有相机时先布置相机并设置 `scene.camera`。检查贴图、模拟缓存、合成器和视频序列编辑器是否影响结果。合成器的 File Output 节点可能写入独立路径，渲染前确认写入位置。

## 渲染与续作

- 启动大任务前一次读取可用内存、显存、磁盘余量和在跑的任务。统一内存设备按同一份容量计算。优先复用同场景的峰值记录，否则先串行试一帧。低清试渲只用于初筛，按首张正式帧校正估算。
- 按单任务峰值、当前可用资源和系统余量限制并发。内存余量未知或不足以并行时串行执行。按单帧大小、剩余帧数、缓存和编码临时空间估算磁盘需求。空间不足时先清理本次已用完的临时文件，确认能容纳输出再继续。
- 长任务用脚本低频监测进度和资源压力。交换空间持续增长或磁盘余量不足时暂停启动后续任务，保留有效结果。
- 按试渲结果选择预览参数。耗时过长时降低预览分辨率和采样数，内存紧张时优先降低预览贴图或细分上限。局部改动优先渲染受影响区域，保留原机位和像素比例。正式出图恢复约定的贴图、采样和完整画幅。影响全局光照、反射或合成时再看完整画面。定稿后按要求的原生分辨率完成各机位验收，不能用放大预览代替。
- 多机位或跨会话任务沿用现有日志或简表，按机位和帧记录工程版本、素材、渲染参数、输出路径和验证状态。中断后先确认原进程是否仍在运行，再检查文件能否解码、尺寸及参数是否匹配，只补缺失、损坏或受改动影响的结果。
- 做前后对比时固定相机、帧和非测试参数。已有基准图符合条件就直接复用。保留对照所需的版本至验收结束，再按入口的清理规则处理。

## GPU 选择与故障排查

将 `gpu` 设为已同步并核验的远端 `gpu.py` 绝对路径。加载工程并选好场景、引擎后，在触发渲染前执行 `--python-exit-code 1 -P "$gpu"`。失败即停止，不去掉检查重跑。Cycles 在 Mac 上只启用 Metal GPU，其他平台选择可用的 GPU 后端。EEVEE 保留原引擎。设置仅对当前进程生效，不写回用户偏好或已有工程。

自写脚本在调用 `bpy.ops.render.render()` 前用 `runpy.run_path(gpu, run_name="__main__")` 执行同一检查（先导入 `runpy`，`gpu` 为脚本绝对路径）。之后不要覆盖设备设置。切换场景或引擎后重新检查。首帧加 `--debug-cycles`，核对日志中 `Path tracing on:` 的实际设备。CPU 参与场景准备或降噪不能证明路径追踪用了 CPU。

出现异常时暂停后续任务，保留日志。DGX Spark 按远程渲染文档排查。仅在用户明确指定本机渲染时，在 Mac 上间隔数秒重复检查，结合渲染进度判断。

```bash
memory_pressure -Q
sysctl vm.swapusage
ps -axo pid,etime,rss,pcpu,comm | grep -i '[b]lender'
ioreg -r -c AGXAccelerator -l | grep -oE '"(Device|Renderer|Tiler) Utilization %"=[0-9]+'
```

检查交换空间用量是否持续上升、是否有并发任务。对照设备名称、Metal 报错、采样进度和 GPU 利用率，必要时对目标进程执行 `sample "$pid" 1` 查看等待位置。单次利用率为零、统计缺失或占用统一内存都不足以判定 GPU 故障。其他平台检查对应的 GPU 后端。

资源允许时用最小场景验证 GPU，再按任务要求复测原场景。仍无法继续时，告知用户已查到的现象、尚未确定的原因和拟使用 CPU 的范围，等待明确确认。获准且内存足够后，仅在本次获准的 Cycles 命令中将 `-P "$gpu"` 换为 `--python-expr 'import bpy; bpy.context.scene.cycles.device="CPU"'`，不得修改全局偏好。未获确认时保持暂停。

## 低成本预览

以下用 Cycles 以原尺寸的 50% 和场景采样上限 4 检查构图。先将 `frame` 设为工程里要检查的实际帧号。修改只在当前进程生效。保留原引擎时去掉 `-E CYCLES` 和采样赋值。避免用预览画质判断最终噪点。

```bash
"$launcher" -b --factory-startup -Y "$src" -E CYCLES --python-exit-code 1 -P "$gpu" \
  --python-expr 'import bpy; s=bpy.context.scene; s.render.resolution_percentage=50; s.cycles.samples=4' \
  -o "$out/preview_####" -F PNG -x 1 -f "${frame:?请先设置预览帧号}"
```

画面全黑先检查活动相机、照明、物体能否参与渲染和相机裁剪范围。构图正确但颜色不对时核对色彩管理、贴图色彩空间和合成节点。预览设置只在当前进程或副本生效。正式对照保持渲染条件一致。

## 透明道具图标

同样按实际机位设置 `frame`。

```bash
"$launcher" -b --factory-startup -Y "$src" -F PNG --python-exit-code 1 -P "$gpu" \
  --python-expr 'import bpy; r=bpy.context.scene.render; r.film_transparent=True; r.image_settings.color_mode="RGBA"; r.resolution_x=r.resolution_y=512; r.resolution_percentage=100' \
  -o "$out/icon_####" -x 1 -f "${frame:?请先设置图标帧号}"
```

透明背景仍会保留场景中的地面几何体。检查 Alpha 通道和边缘。需要透明度时交付 RGBA PNG 或序列，普通 H.264 MP4 无法保留 Alpha。

## 动画、续渲和缺帧

长任务先输出独立 PNG，便于补帧和重复编码。正式渲染固定分辨率、色彩管理、采样和相机。补给箱示例的 1 至 96 帧包含两端，24 fps 共 4 秒。第 97 帧与第 1 帧同一机位，循环时不输出第 97 帧。实际帧率是 `fps / fps_base`，例如 30000/1001 应保留分数。

```bash
# 只补缺失的帧，下例假定第 8、13 至 16 帧缺失
"$launcher" -b --factory-startup -Y "$src" --python-exit-code 1 -P "$gpu" -o "$out/frames/frame_####" -F PNG -x 1 -f 8,13..16

# 从第 49 帧续渲至 96 帧。确认这个范围没有需要保留的帧
"$launcher" -b --factory-startup -Y "$src" --python-exit-code 1 -P "$gpu" -o "$out/frames/frame_####" -F PNG -x 1 -s 49 -e 96 -j 1 -a
```

物理模拟先烘焙并检查缓存后再跳帧。参数、素材或工程改变后换新目录，避免混用两次输出。`-j 1` 表示逐帧渲染，跳帧预览不能当成连续序列直接交给编码脚本。

## 合成与核验

[encode.py](../scripts/encode.py) （将 `encoder` 设为渲染主机上该脚本的绝对路径）接收非负起始帧、包含末帧的范围和帧率。文件名格式为 `frame_0001.png`。先检查缺帧和空文件，再调用 FFmpeg，最后用 ffprobe 核对帧数与帧率。输入应为同尺寸、已确定背景的普通 SDR 图片。奇数宽高会向右或向下补齐至偶数。默认输出无声 MP4，不会带入工程音轨。

```bash
python3 "$encoder" "$out/frames" "$out/turntable.mp4" --start 1 --end 96 --fps 24 --crf 18
```

手动处理其他编码参数时可改下面的模板。输入帧率放在 `-i` 前，`-frames:v` 是帧数。原生命令遇到断号可能提前结束，必须核对输出。以下假设宽高都是偶数。

```bash
ffmpeg -n -framerate 24 -start_number 1 -i "$out/frames/frame_%04d.png" \
  -frames:v 96 -an -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart "$out/manual.mp4"
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,avg_frame_rate,nb_frames,duration -of json "$out/manual.mp4"
```

抽看开头、中间、结尾和循环接缝，确认没有裁切、闪烁、重复停顿或意外变速。编码失败后先检查部分输出，重试用新文件名。

参考 [Blender 后台渲染](https://docs.blender.org/manual/en/latest/advanced/command_line/render.html) 和 [FFmpeg image2](https://ffmpeg.org/ffmpeg-formats.html#image2)。
