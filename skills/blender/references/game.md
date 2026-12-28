# 游戏资产

## 游戏模型与展示

新建或修改造型先读[建模与看图验收](modeling.md)。根据目标平台、同屏数量和最近观察距离分配面数。简化时保留轮廓、明显空隙和活动关节。浅浮雕等细节可从高模烘焙到低模，回看斜角和近景，检查接缝、投射串色和细节丢失。

[prop.py](../scripts/prop.py) 仅演示简单补给箱。`box` 适用于箱体这类长方体部件。先确定尺寸，再应用缩放，最后加倒角，避免不同方向的圆角宽度不一致。

示例按 1 单位表示 1 米设计，根节点在箱底中心，便于在地面摆放。门和武器应把旋转中心放在铰链和握把位置。相机围绕 `aim` 运动，模型保持静止。调大 `ortho_scale` 能留出更多画面空间。换成长条模型时检查转到斜角的帧是否裁边。

材质复用 Principled BSDF。纯色道具可直接导出，纹理模型检查 UV、法线和贴图路径。颜色贴图按颜色读取，粗糙度、金属度和法线贴图用 Non-Color。复杂程序材质先在副本烘焙到 UV 贴图。烘焙法线前固定最终拓扑和三角化方式。

## 地图与游戏性能

制作游戏资产时检查目标平台的开销预算。修改已有场景时，在代表性机位比较改动前后数据。只做评估时保留原工程和画质设置，不执行优化。

- 分开统计独立网格与重复实例，列出求值后三角面增量最大的物体。检查重复的货架、箱体是否能共用网格或实例，有目标引擎环境时再核对导入后的实例复用情况。
- 区分唯一材质数量、物体材质槽数和贴图数量。按实际分辨率、通道、格式和复用情况估算纹理占用，注明压缩格式、多级渐远纹理（Mipmaps）和流送假设。文件大小不能直接换算为显存，材质槽数也不能直接换算为绘制次数。
- 同时检查动态阴影、透明叠层和体积雾。任务包含引擎实测时，固定目标设备和分辨率，在引擎里走同一路线，比较 CPU、GPU 帧耗时和显存峰值。只有 Blender 数据时，仅报告风险和待测项。

## 检查与导出

[asset.py](../scripts/asset.py) 输出以 `ASSET` 开头的 JSON。加 `--collection Prop` 只检查指定集合及子集合。三角面按当前帧逐个网格物体求和，共用网格的多个物体会分别计数，额外生成的实例不计入。尺寸为 Blender 单位。脚本列出缩放、UV 层名和网格材质名。检查 UV 内容、物体级材质覆盖、修改器前后差值或贴图占用时另行读取数据。这些统计不能判定穿模、悬浮或曲面质量。

静态导出限定为独立集合中的网格和空物体。保留源工程修改器，导出时求值并转换到 glTF 的 Y 向上坐标。相机、灯光放在集合外。不要再手动加一次轴转换。检查外部父节点、隐藏对象和依赖其他集合的修改器。脚本不负责烘焙所有依赖。

在新进程回读，核对对象、材质、动作和方向。示例应有 SupplyCase 根节点和 11 个网格。

```bash
blender -b --factory-startup -Y --python-exit-code 1 --python-expr '
import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
for o in bpy.context.scene.objects:
    print(o.name, o.type, tuple(round(x, 3) for x in o.dimensions))
print(list(bpy.data.materials.keys()), list(bpy.data.actions.keys()))
' -- "$out/case.glb"
```

导入 UE、Cocos Creator 等引擎前，确认项目版本和导入器支持的格式。用项目中的参照物检查实际尺寸、朝向、枢轴、背面剔除、透明度和碰撞体。引擎里的材质和绘制次数需在运行时检查。

## 骨骼、形态键与其他格式

静态脚本会拒绝骨架和形态键。角色单独写导出脚本，集合包含骨架、蒙皮网格和必要父节点。保留绑定姿势，不随意应用骨架变换。按项目的动作或 NLA 组织方式导出，逐段验证动作名称、首尾姿势、根运动和权重。形态键需要保留顶点对应关系，关闭导出时应用修改器。

在本机查看可用参数，按目标格式选用。下方为 Blender 内置 Python 片段，假设 `dst` 是新的绝对输出路径。

```python
import bpy
print(list(bpy.ops.export_scene.gltf.get_rna_type().properties.keys()))
bpy.ops.export_scene.gltf(filepath=dst, collection="Character", export_format="GLB",
                          export_apply=False, export_skins=True, export_morph=True,
                          export_animations=True)
```

若项目要求 FBX，显式选择所需对象后用 `bpy.ops.export_scene.fbx(filepath=dst, use_selection=True, add_leaf_bones=False)`。按导入器要求确定轴向和动画选项。后台初始选中状态可能来自上次保存，不能假定选中的是目标对象。

## 批量处理同一命名规范的工程

每个文件独立启动，避免对象和材质串到下一个工程。以下在子 shell 中执行，任一导出失败就停止。把 `input` 换成实际目录。

```bash
(
  for file in "$input"/*.blend; do
    base=$(basename "$file" .blend)
    blender -b --factory-startup -Y "$file" --python-exit-code 1 \
      -P scripts/asset.py -- --collection Prop --glb "$out/$base.glb" || exit 1
  done
)
```

参考 [glTF 导出说明](https://docs.blender.org/manual/en/latest/addons/scene_gltf2.html) 和 [Python 导出操作符](https://docs.blender.org/api/current/bpy.ops.export_scene.html)。
