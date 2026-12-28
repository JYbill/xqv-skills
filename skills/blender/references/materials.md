# 批量材质优化

在包含 `scripts/optimize_materials.py` 的技能目录设置 `tool`，再切换至项目目录执行示例。换成实际工程和集合名。脚本使用系统 Python 3.9+ 启动独立的 Blender 进程，依赖 Blender 自带的 NumPy 和 OpenImageIO。支持 `--blender` 或 `BLENDER_BIN` 指定可执行文件。实测环境为 Blender 5.3.1。

## 预览与另存

```bash
tool="$PWD/scripts/optimize_materials.py"
cd "${project:?请先设置项目目录}" || exit 1
python3 "$tool" Map.blend --collection "Loading bay" --preset 4K --preview
# 核对预览后再执行下一条
python3 "$tool" Map.blend --collection "Loading bay" --preset 4K --apply
```

- 默认只预览，在当前目录创建唯一的结果目录。预览只写 `matched.csv`、`skipped.csv` 和 `plan.json`，不会保存工程。指定 `--out` 时使用全新目录，放在所有素材目录之外。
- 加上 `--map project.json` 使用项目规则。先读预览中的物体、原材质、候选贴图、平铺尺寸、纹素密度和跳过原因。应用时沿用同一输入、映射、范围和档位。已获实施授权且预览符合预期时直接继续。用户只要预览时不应用。
- 应用需要集合、项目 `scope` 中的 `bounds_m`、`collections`、`objects` 之一，或明确的 `--all`。可重复传入 `--collection`，包含子集合。命令行和项目范围取交集，`--all` 不会取消项目边界。以当前保存帧和视图层中可见且参与渲染的静态网格为准。跨界对象整件跳过。非网格、隐藏和范围外的数量见 `excluded_objects`。
- 应用从原件重新计算匹配，另存 `<原名>-<档位>.blend` 并在全新进程中打开。无匹配时只写清单。脚本从不就地更新，不下载资源，不改共享库。再次处理已优化副本会跳过已处理槽位。切换档位时从同一原件开始。

## 匹配依据

首选项目定义。原有保护、特殊表面、冲突和质量检查仍有效。普通模式对物体名和材质名分词，中英文均可。只有唯一类别才自动选择，不能可靠判断时保留原样。标签、玻璃、灯光、法线贴图、节点组、已有资产和手工节点默认保留。给物体、网格、材质或上级集合增加真值自定义属性 `pbr_keep` 可显式保护。

下载和自制的共享材质统一放在 `~/workspace/blender/assets/materials/<材质标识>/`，贴图放在各自的 `textures/` 下。用 `Source.txt` 或 `README.txt` 记录来源。默认只搜索这一个共享库。可用 `--assets` 更换共享库根目录，显式传入 `--supplements` 时才搜索额外的素材库，同名材质优先使用共享库版本。项目 `assets` 可单独指定本项目的素材。项目路径按映射文件所在目录解析，通道路径按各自的素材目录解析。

内置标识包括 smooth_concrete_floor、worn_concrete_floor、blue_metal_plate、rusty_painted_metal、snow_02 和 rough_wood。普通墙和地默认分别使用 worn_concrete_floor 和 smooth_concrete_floor，金属默认使用蓝色涂层板。材质与场景不符时用项目规则指定。新素材可以在项目 `assets` 里声明，或在独立素材目录放入以下 `material.json`。尺寸须来自扫描说明或实物测量。仅在资产浏览器标记了材质，脚本仍无法判断新素材的类别与尺寸。优先在项目映射中补全 `kind` 和 `tile_m`，不改共享原件。

```json
{
  "kind": "wood",
  "tile_m": [1.2, 0.6],
  "grain": "u",
  "maps": {
    "color": "textures/oak_basecolor.png",
    "roughness": "textures/oak_rough.png",
    "normal": "textures/oak_nor_gl.exr",
    "height": "textures/oak_disp.png"
  }
}
```

`kind` 支持 wall、floor、metal、wood、ice、stone、brick 和 asphalt。方形贴图可用一个正数表示边长。木纹方向取 u 或 v。省略 `maps` 时按常见文件名识别。颜色使用 sRGB，粗糙度、OpenGL 切线法线、可选高度和金属度使用 Non-Color。需要独立的颜色、粗糙度、法线三张图。仅有 DX 法线、打包 ORM、缺少物理尺寸或同一通道有无法区分的候选时，先补齐资料或显式指定对应贴图。不要把模型专用 UV 图集当成可平铺扫描。

## 项目映射

```json
{
  "version": 1,
  "scope": {
    "collections": ["Loading bay"],
    "bounds_m": [-6, -4, -0.5, 6, 5, 4],
    "rules_only": true
  },
  "protect": {"material": ["Painted by hand*", "Decal*"], "object": "Hero*"},
  "defaults": {"metal": "rusty_painted_metal"},
  "assets": {
    "oak": {"path": "local/oak", "kind": "wood", "tile_m": [1.2, 0.6], "grain": "u"}
  },
  "rules": [
    {
      "id": "Boards",
      "match": {"object": ["Slat*", "Runner*"], "material": "Timber*"},
      "kind": "wood", "asset": "oak", "mode": "layer", "strength": 0.55, "uv": "box",
      "effects": {"wear": 0.25, "dirt": 0.2, "scratches": 0.12}
    },
    {
      "id": "Apron",
      "match": {"collection": "Loading bay", "object": "Deck*"},
      "kind": "floor", "asset": "smooth_concrete_floor",
      "effects": {"dirt": 0.3, "puddles": 0.72},
      "wet_spots_m": [[2.4, -1.2, 0, 0.55]]
    }
  ]
}
```

- `scope.collections` 使用准确集合名。`scope.objects` 可填物体名称模式列表。`bounds_m` 是世界坐标中的最小 XYZ、最大 XYZ，单位为米。`rules_only` 只允许明确匹配的规则，适合样板区。可用 `expect` 指定工程应有的 `camera`、`frame` 或 `collection`，不符时中止。
- `match` 的 object、material、collection 条件同时满足，同字段多个模式满足任意一个即可。忽略大小写，支持 `*` 和 `?`。保护规则任一匹配即保留。命中多条处理规则时跳过。单条规则可指定资产，未指定时依次看项目默认、内置首选和唯一候选。
- `replace` 默认仅填补空槽或替换简单着色器。`layer` 用于确认可以叠层的旧材质，保留原节点分支，在副本中按 `strength` 混合。已有高质量材质和保护标记优先。可选 `tint` 为 0 到 1 的线性 RGB，对新层染色。
- 效果默认关闭，强度范围 0 到 1。磨损、污渍和划痕同时影响颜色、粗糙度和凹凸。积水仅用于朝上的地坪。优先指定 `wet_spots_m` 中每一处的世界 XYZ 和半径，单位为米。省略位置时按空间噪声生成斑块。已有手工贴花和积水不要重复叠加。
- `uv` 默认 auto。优先尝试在新 UV 中校准原展开，比例不合适时尝试简单圆柱和轴向平面。existing、cylinder、box 可指定单一方法。box 适合板件，木纹沿四边面长边。曲面不要强行拆成平面。角点按场景单位和世界变换换算，纹理相位按物体和槽位稳定错开。原 UV、原网格坐标和范围外的共享实例保持原样。
- `plan.json` 中 `old_uv_if_reused` 是将候选贴图直接接到原 UV 的估算值，无法反映旧程序化材质的全部缩放。`density` 为新 UV 的实测值，`texels_per_m` 是颜色图沿三角形两个主方向的面积加权中位数，`deviation_area` 是比例偏差超过 5% 的面积占比。基础面偏差面积超过 5% 或存在严重压缩时跳过。回读报告另列修改器生效后的数据，倒角和端面需看局部实图。

## 档位与验收

- 2K 性能优先。新贴图最长边 2048 像素，单次纹理采样，减少噪声细节层数。
- 4K 画质优先，默认档。最长边 4096 像素，同步错开两套采样坐标以减轻重复。
- 8K 展示渲染。最长边 8192 像素，增加细节层数。已有同色彩空间、同内容的内嵌原图可以复用。

档位同时改变采样方式或细节层数，不能直接用来判断分辨率的影响。只对比贴图清晰度时固定节点和采样方式，仅改变贴图分辨率。档位不会放大低分辨率输入，不降级原场景已经使用的贴图，也不修改相机、灯光和出图分辨率。新贴图内嵌到副本。检查 `images.json` 中缺失列表、`verified.json` 中的原场景校验、材质连接和 UV 密度。出现 `.unverified` 或校验异常时先排查，不将其作为成品。

用相同帧、同一真实相机及相同采样、滤波、光照和色彩管理渲染前后图。兼顾全景与可见的改动近景，放大查看木纹方向、拼缝、重复和反光。单独说明保留项、未处理项和场景限制。Blender 的节点与静帧不能证明游戏运行时表现。导出前按[游戏资产](game.md)检查是否需要烘焙，在目标引擎实际测量帧率。
