# 渲染与视频

按[渲染限制](../SKILL.md#渲染限制)选择主机。在执行主机上用绝对路径设置 Blender 启动脚本或可执行文件 `launcher`、工程 `src` 和本次独立输出目录 `out`。先用场景检查命令确认活动相机、起止帧和实际帧率。多场景工程在文件名后加 `-S '场景名'`。没有相机时先布置相机并设置 `scene.camera`。检查贴图、模拟缓存、合成器和视频序列编辑器是否影响结果。合成器的 File Output 节点可能写入独立路径，渲染前确认写入位置。

## 渲染与续作

- 启动大任务前一次读取可用内存、显存、磁盘余量和在跑的任务。统一内存设备按同一份容量计算。优先复用同场景的峰值记录，否则先串行试一帧。低清试渲只用于初筛，按首张正式帧校正估算。
- 同场景多机位优先在同一 Blender 进程内依次渲染。按单任务内存峰值和当前可用内存决定并发数，预留系统用量，余量未知或不足时串行。估算剩余帧、缓存和编码所需空间。空间不足时只清理符合[清理条件](../SKILL.md#临时文件与备份)的文件，确认空间足够再继续。
- 长任务定期检查资源。交换空间持续增长或磁盘余量不足时暂停启动后续任务，保留有效结果。
- 画质以用户和项目约定为准。预览降低分辨率和采样，内存紧张时限制贴图尺寸。正式恢复目标分辨率、贴图精度、采样和降噪设置。极致在正式基础上按画面细节提高贴图精度和采样，核对降噪后细节。
- 局部改动优先渲染受影响区域，保留原机位和像素比例。影响全局光照、反射或合成时复查全图。定稿按目标原生分辨率验收各机位，不用放大预览代替。
- 多机位或跨会话任务在项目日志中记录主机、进程号、工程版本、素材、机位、帧范围、参数、输出路径和验收状态。

## 实时进度与跨会话续作

- 长任务默认提供自动刷新的进度页，按远端日志和有效帧显示进度条、已完成帧数、总帧数、百分比和预计剩余时间。按需展示最新画面和已完成片段，预览失败不阻塞渲染。
- 用户自行等待时，确认渲染、合成和进度记录可独立运行，告知进度入口和重连方式后结束会话，停止轮询。若无法保证断线后继续运行，提前说明限制。
- 接手时主动核对原会话、进程、日志和输出。运行中不重复提交，中断后只补缺失、损坏或参数不符的帧。帧齐后只重试失败的合成或回传，成片已就绪则继续验收。

## 画面验收

实际打开成图，检查尺寸、构图、材质、反射、噪点和缺图。前后对比复用有效基准图，固定相机、帧及非测试参数（采样、滤波、光照和色彩管理等），检查全景和改动区域特写。保留对照版本至验收结束。

## GPU 选择与故障排查

将 `gpu` 设为执行主机上已核验的 [gpu.py](../scripts/gpu.py) 绝对路径。即使工程保存为 CPU 或使用 `--factory-startup` 也必须检查。加载工程并选好场景、引擎后，在触发渲染前执行 `--python-exit-code 1 -P "$gpu"`。失败即停止，不去掉检查重跑。Cycles 在 Mac 上只启用 Metal GPU，其他平台选择可用的 GPU 后端。EEVEE 保留原引擎。设置仅对当前进程生效，不写回用户偏好或已有工程。

自写脚本在调用 `bpy.ops.render.render()` 前用 `runpy.run_path(gpu, run_name="__main__")` 执行同一检查（先导入 `runpy`，`gpu` 为脚本绝对路径）。之后不要覆盖设备设置。切换场景或引擎后重新检查。首帧加 `--debug-cycles`，核对日志中 `Path tracing on:` 的实际设备。CPU 参与场景准备或降噪不能证明路径追踪用了 CPU。

报错、停滞或发现 CPU 路径追踪时暂停后续帧，保留日志，检查内存压力和实际 GPU 后端。参见 [DGX Spark 排查](remote-render.md#共用-gpu-与降噪排查)或[本机 Metal 排查](metal.md)。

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

将相机轨迹、关键帧和机位切换保存在独立的 `.blend` 工程中，复用前检查首尾帧和转场。

使用驱动器时，先在与正式任务相同的启动选项下测试一个代表性部件。核对变量路径和表达式，用 `scene.frame_set()` 切到起点、中间和终点，读取求值后的属性或变换，与预期比较。即使脚本正常退出，驱动失效、部件未动或位置异常也要先修正，再批量生成。正式渲染固定分辨率、色彩管理和采样，保留实际帧率 `fps / fps_base`。循环示例见[补给箱与转台](turntable.md)。

默认在 Spark 上用一条命令逐帧保存 PNG，全部成功后自动[合成并核验 MP4](#合成与核验)。启动前核对编码依赖，按工程设置首帧 `start`、末帧 `end` 和实际帧率 `fps`。以下命令用于新任务，续渲时只补缺帧。

```bash
mkdir "$out/frames" &&
  "$launcher" -b --factory-startup -Y "$src" --python-exit-code 1 -P "$gpu" \
    -o "$out/frames/frame_####" -F PNG -x 1 -s "$start" -e "$end" -j 1 -a &&
  python3 "$encoder" "$out/frames" "$out/tour.mp4" --start "$start" --end "$end" --fps "$fps"
```

```bash
# 只补缺失的帧，下例假定第 8、13 至 16 帧缺失
"$launcher" -b --factory-startup -Y "$src" --python-exit-code 1 -P "$gpu" -o "$out/frames/frame_####" -F PNG -x 1 -f 8,13..16

# 从第 49 帧续渲至 96 帧。确认这个范围没有需要保留的帧
"$launcher" -b --factory-startup -Y "$src" --python-exit-code 1 -P "$gpu" -o "$out/frames/frame_####" -F PNG -x 1 -s 49 -e 96 -j 1 -a
```

物理模拟先烘焙并检查缓存后再跳帧。参数、素材或工程改变后换新目录，避免混用两次输出。`-j 1` 表示逐帧渲染，跳帧预览不能当成连续序列直接交给编码脚本。

## 合成与核验

Spark 使用 APT 管理的 `/usr/bin/ffmpeg` 和 `/usr/bin/ffprobe`。在实际编码环境中用 `command -v ffmpeg ffprobe` 核对路径，分别检查版本，用 `ffmpeg -hide_banner -encoders` 确认有 `libx264`。不要从项目目录加载旧工具或注入临时动态库。缺失时先检查环境变量和 APT 安装状态。获准安装时先用 `apt-get -s --no-install-recommends install ffmpeg` 核对变更，再安装并用短序列验证编码和解码。系统工具不列入项目清理清单。

用 Blender 完成镜头、特效和画面合成。系统 Python 3 调用 FFmpeg 编码，ffprobe 检查视频参数。将 `encoder` 设为执行主机上 [encode.py](../scripts/encode.py) 的绝对路径。脚本接收非负起始帧、包含末帧的范围和帧率。文件名格式为 `frame_0001.png`。先检查缺帧和空文件，再调用 FFmpeg，最后用 ffprobe 核对帧数与帧率。输入应为同尺寸、已确定背景的普通 SDR 图片。奇数宽高会向右或向下补齐至偶数。默认输出无声 MP4，不会带入工程音轨。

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
