# 仪表盘与视图

先读[模板约定](http-api.md#扩展模板约定)。仪表盘详情用 v2，分享设置仍用 v1。开启分享会改变访问范围。PATCH 使用 RFC 6902 操作数组，先读取目标再核对修改路径。锁定与删除锁分别表示锁定、解锁。公开链接的读取不发送密钥。

## 查询

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 仪表盘列表 | `curl -q "${auth[@]}" "$base/api/v2/dashboards" --url-query "limit=20"` | 可选 query, sort, order, offset |
| 仪表盘详情 | `curl -q "${auth[@]}" "$base/api/v2/dashboards/${id:?}"` | — |
| 系统仪表盘 | `curl -q "${auth[@]}" "$base/api/v2/dashboards/system/${name:?}"` | — |
| 仪表盘分享 | `curl -q "${auth[@]}" "$base/api/v1/dashboards/${id:?}/public"` | — |
| 公开仪表盘 | `curl -q -fsS "$base/api/v2/public/dashboards/${id:?}"` | — |
| 公开面板数据 | `curl -q -fsS "$base/api/v2/public/dashboards/${id:?}/panels/${key:?}/query_range"` | 可选 startTime, endTime |
| 个人仪表盘 | `curl -q "${auth[@]}" "$base/api/v2/users/me/dashboards"` | 可选 query, sort, order, limit, offset |
| 仪表盘列表视图 | `curl -q "${auth[@]}" "$base/api/v2/dashboard_views"` | — |
| 保存的视图列表 | `curl -q "${auth[@]}" "$base/api/v2/saved_views"` | 可选 source, name |
| 保存的视图详情 | `curl -q "${auth[@]}" "$base/api/v2/saved_views/${id:?}"` | — |
| 快速过滤器 | `curl -q "${auth[@]}" "$base/api/v2/quick_filters"` | — |
| 快速过滤器 | `curl -q "${auth[@]}" "$base/api/v2/quick_filters/${source:?}"` | — |

## 修改与外部操作

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 创建仪表盘 | `curl -q "${auth[@]}" "$base/api/v2/dashboards" --json @- <<< "${payload:?}"` | 提供 schemaVersion、tags、spec 和唯一 name 或 generateName=true |
| 局部更新仪表盘 | `curl -q "${auth[@]}" -X PATCH "$base/api/v2/dashboards/${id:?}" --json @- <<< "${payload:?}"` | 数组元素 op, path |
| 更新仪表盘 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/dashboards/${id:?}" --json @- <<< "${payload:?}"` | 必填 schemaVersion, name, tags, spec |
| 克隆仪表盘 | `curl -q "${auth[@]}" -X POST "$base/api/v2/dashboards/${id:?}/clone"` | — |
| 锁定仪表盘 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/dashboards/${id:?}/lock"` | — |
| 迁移仪表盘 | `curl -q "${auth[@]}" -X POST "$base/api/v2/dashboards/${id:?}/migrate"` | — |
| 启用公开分享 | `curl -q "${auth[@]}" "$base/api/v1/dashboards/${id:?}/public" --json @- <<< "${payload:?}"` | 字段 defaultTimeRange, timeRangeEnabled |
| 更新仪表盘分享 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/dashboards/${id:?}/public" --json @- <<< "${payload:?}"` | 字段 defaultTimeRange, timeRangeEnabled |
| 收藏仪表盘 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/users/me/dashboards/${id:?}/pins"` | — |
| 创建仪表盘列表视图 | `curl -q "${auth[@]}" "$base/api/v2/dashboard_views" --json @- <<< "${payload:?}"` | 必填 name, data |
| 更新仪表盘列表视图 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/dashboard_views/${id:?}" --json @- <<< "${payload:?}"` | 必填 name, data |
| 创建保存的视图 | `curl -q "${auth[@]}" "$base/api/v2/saved_views" --json @- <<< "${payload:?}"` | 必填 source, schemaVersion, spec |
| 更新保存的视图 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/saved_views/${id:?}" --json @- <<< "${payload:?}"` | 必填 source, schemaVersion, spec |
| 更新快速过滤器 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/quick_filters/${source:?}" --json @- <<< "${payload:?}"` | 必填 filters |

## 删除与撤销

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 删除仪表盘 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/dashboards/${id:?}"` | — |
| 解锁仪表盘 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/dashboards/${id:?}/lock"` | — |
| 关闭公开分享 | `curl -q "${auth[@]}" -X DELETE "$base/api/v1/dashboards/${id:?}/public"` | — |
| 取消收藏 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/users/me/dashboards/${id:?}/pins"` | — |
| 删除仪表盘列表视图 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/dashboard_views/${id:?}"` | — |
| 删除保存的视图 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/saved_views/${id:?}"` | — |

## 修改仪表盘标签

先取 v2 详情并保留仍需使用的标签。下例替换整个标签数组，仅在明确要用这组标签时执行。

```bash
payload='[{"op":"replace","path":"/tags","value":["backend","rpc"]}]'
curl -q "${auth[@]}" -X PATCH "$base/api/v2/dashboards/${id:?}" --json @- <<< "${payload:?}"
```

## 请求体索引

| 方法与路径 | OpenAPI 类型 |
| --- | --- |
| `POST /api/v2/dashboards` | `DashboardtypesPostableDashboardV2` |
| `PATCH /api/v2/dashboards/{id}` | `DashboardtypesPatchableDashboardV2` |
| `PUT /api/v2/dashboards/{id}` | `DashboardtypesUpdatableDashboardV2` |
| `POST /api/v1/dashboards/{id}/public` | `DashboardtypesPostablePublicDashboard` |
| `PUT /api/v1/dashboards/{id}/public` | `DashboardtypesUpdatablePublicDashboard` |
| `POST /api/v2/dashboard_views` | `DashboardtypesPostableDashboardView` |
| `PUT /api/v2/dashboard_views/{id}` | `DashboardtypesPostableDashboardView` |
| `POST /api/v2/saved_views` | `SavedviewtypesPostableSavedView` |
| `PUT /api/v2/saved_views/{id}` | `SavedviewtypesUpdatableSavedView` |
| `PUT /api/v2/quick_filters/{source}` | `QuickfiltertypesUpdatableQuickFilters` |

## V2 看板导出与复用

以下步骤使用 jq。先在同一 Bash 会话准备[认证](http-api.md#环境与认证)。v0.156.0 的列表在 `.data.dashboards[]`，显示标题是 `.spec.display.name`。按 `.data.total` 和 offset 分页。接口 V2 与结构版本 `schemaVersion: v6` 含义不同。

```bash
set -o pipefail
umask 077
work=$(mktemp -d)
dash="$base/api/v2/dashboards"
curl -q "${auth[@]}" "$dash" --url-query 'limit=50' --url-query 'offset=0' |
jq -e 'select(.status=="success")|.data|{total,items:[.dashboards[]|{id,name,title:.spec.display.name}]}'
```

从列表选定 `id`，保留原响应做备份。导出新建模板时去掉源实例 ID、组织、作者、锁和时间字段，保留内部面板引用、变量与布局。审查查询、描述、链接、标签及默认值，去除凭据与不适用的环境绑定。

```bash
curl -q "${auth[@]}" "$dash/${id:?}" -o "$work/source.json" &&
jq -e 'select(.status=="success")|.data|
  select(.schemaVersion=="v6" and (.spec.panels|type=="object")) |
  {schemaVersion,generateName:true,tags:(.tags // []),spec}' "$work/source.json" > "$work/dashboard.json" &&
jq -e '.spec|((.panels|keys|map("#/spec/panels/"+.)|sort)==
  ([.layouts[].spec.items[].content["$ref"]]|sort))' "$work/dashboard.json"
```

上述引用检查适用于 Grid 布局，其他布局按实际结构核对。可通过 [Import JSON](https://signoz.io/docs/dashboards/import-dashboard/) 导入。使用固定名称时将 `generateName` 换成目标实例中唯一的 `name`。只有明确获准在目标实例新建时才执行下例，跨实例时重新核对 URL 和密钥并更新 `dash`。不要用创建模板直接覆盖已有看板。

```bash
dash="$base/api/v2/dashboards"
curl -q "${auth[@]}" "$dash" --json "@$work/dashboard.json" -o "$work/created.json" &&
new_id=$(jq -er 'select(.status=="success")|.data.id|strings|select(length>0)' "$work/created.json") &&
curl -q "${auth[@]}" "$dash/$new_id" -o "$work/imported.json" &&
jq -e --slurpfile src "$work/dashboard.json" '
  .status=="success" and .data.spec==$src[0].spec and .data.tags==$src[0].tags
' "$work/imported.json"
```

创建响应没有 ID 或请求超时时，先重新列出看板定位新资源。比对不一致时检查服务端默认值。切换变量检查面板数据、单位、图例和刷新，不把 JSON 能解析当成导入成功。

## 独立复测面板

- 从 `.spec.panels[].spec.queries[] .spec.plugin.spec.queries` 提取查询，保留公式引用和相关的 A、B 等子查询。将变量换成目标服务的实际标签值，按类型正确引用。全选要遵循原面板的匹配语义，别直接传 `__ALL__`。
- 对单独测试的隐藏子查询，仅在请求副本中设置 `spec.disabled=false`。否则可能出现 `all queries are disabled`。不要改写存档中的隐藏状态。
- 在同一开始、结束时间和步长下分别向 `POST /api/v5/query_range` 提交修改前后的请求。核对 `data.warning`、序列标签和数值，容忍空的 `aggregations` 和 `series`，见[排错说明](troubleshooting.md)。缺少错误样本时单独注明。
