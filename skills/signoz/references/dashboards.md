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
| 创建仪表盘 | `curl -q "${auth[@]}" "$base/api/v2/dashboards" --json @- <<< "${payload:?}"` | 必填 schemaVersion, tags, spec |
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
