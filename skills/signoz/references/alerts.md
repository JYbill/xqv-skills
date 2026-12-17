# 告警与通知

先读[模板约定](http-api.md#扩展模板约定)。区分当前告警、规则定义和历史事件。规则列表用 v3，详情和编辑用 v2。历史时间线后续页使用 cursor。测试规则和测试通知渠道都可能向外发送消息。克隆规则会继承启用状态，可能重复告警。渠道修复可能拆分或删除配置，默认仅做诊断。

## 查询

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 当前告警 | `curl -q "${auth[@]}" "$base/api/v1/alerts"` | — |
| 告警规则列表 | `curl -q "${auth[@]}" "$base/api/v3/rules" --url-query "limit=20"` | 可选 query, states, sort, order, offset |
| 告警规则 | `curl -q "${auth[@]}" "$base/api/v2/rules/${id:?}"` | — |
| 历史标签名 | `curl -q "${auth[@]}" "$base/api/v2/rules/${id:?}/history/filter_keys"` | 可选 signal, source, limit, startUnixMilli, endUnixMilli, fieldContext, fieldDataType, metricName, metricNamespace, searchText |
| 历史标签值 | `curl -q "${auth[@]}" "$base/api/v2/rules/${id:?}/history/filter_values"` | 可选 signal, source, limit, startUnixMilli, endUnixMilli, fieldContext, fieldDataType, metricName, metricNamespace, searchText, name, existingQuery |
| 历史状态 | `curl -q "${auth[@]}" "$base/api/v2/rules/${id:?}/history/overall_status" --url-query "start=$start_ms" --url-query "end=$end_ms"` | — |
| 触发与恢复统计 | `curl -q "${auth[@]}" "$base/api/v2/rules/${id:?}/history/stats" --url-query "start=$start_ms" --url-query "end=$end_ms"` | — |
| 状态时间线 | `curl -q "${auth[@]}" "$base/api/v2/rules/${id:?}/history/timeline" --url-query "start=$start_ms" --url-query "end=$end_ms" --url-query "limit=20"` | 可选 state, filterExpression, order, cursor |
| 主要贡献项 | `curl -q "${auth[@]}" "$base/api/v2/rules/${id:?}/history/top_contributors" --url-query "start=$start_ms" --url-query "end=$end_ms"` | — |
| 通知渠道列表 | `curl -q "${auth[@]}" "$base/api/v2/notification_channels" --url-query "limit=20"` | 可选 query, kind, sort, order, offset |
| 通知渠道详情 | `curl -q "${auth[@]}" "$base/api/v2/notification_channels/${id:?}"` | — |
| 告警路由列表 | `curl -q "${auth[@]}" "$base/api/v1/route_policies"` | — |
| 告警路由详情 | `curl -q "${auth[@]}" "$base/api/v1/route_policies/${id:?}"` | — |
| 维护窗口列表 | `curl -q "${auth[@]}" "$base/api/v1/downtime_schedules"` | 可选 active, recurring |
| 维护窗口详情 | `curl -q "${auth[@]}" "$base/api/v1/downtime_schedules/${id:?}"` | — |
| 规则列表视图 | `curl -q "${auth[@]}" "$base/api/v2/rule_views"` | — |

## 修改与外部操作

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 局部更新告警规则 | `curl -q "${auth[@]}" -X PATCH "$base/api/v2/rules/${id:?}" --json @- <<< "${payload:?}"` | 按需提交变更字段 |
| 更新告警规则 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/rules/${id:?}" --json @- <<< "${payload:?}"` | 必填 alert, alertType, ruleType, condition, evaluation, schemaVersion, notificationSettings |
| 创建告警规则 | `curl -q "${auth[@]}" "$base/api/v2/rules" --json @- <<< "${payload:?}"` | 必填 alert, alertType, ruleType, condition, evaluation, schemaVersion, notificationSettings |
| 克隆规则 | `curl -q "${auth[@]}" -X POST "$base/api/v2/rules/${id:?}/clone"` | — |
| 创建通知渠道 | `curl -q "${auth[@]}" "$base/api/v2/notification_channels" --json @- <<< "${payload:?}"` | 必填 config |
| 更新通知渠道 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/notification_channels/${id:?}" --json @- <<< "${payload:?}"` | 必填 config |
| 修复渠道 | `curl -q "${auth[@]}" "$base/api/v2/notification_channels/${id:?}/repair" --url-query "apply=false" --json @- <<< '{"apply":false}'` | 仅预览 |
| 创建告警路由 | `curl -q "${auth[@]}" "$base/api/v1/route_policies" --json @- <<< "${payload:?}"` | 必填 expression, channels, name |
| 更新告警路由 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/route_policies/${id:?}" --json @- <<< "${payload:?}"` | 必填 expression, channels, name |
| 创建维护窗口 | `curl -q "${auth[@]}" "$base/api/v1/downtime_schedules" --json @- <<< "${payload:?}"` | 必填 name, schedule |
| 更新维护窗口 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/downtime_schedules/${id:?}" --json @- <<< "${payload:?}"` | 必填 name, schedule |
| 创建规则列表视图 | `curl -q "${auth[@]}" "$base/api/v2/rule_views" --json @- <<< "${payload:?}"` | 必填 name, data |
| 更新规则列表视图 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/rule_views/${id:?}" --json @- <<< "${payload:?}"` | 必填 name, data |

## 发送测试通知

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 测试规则 | `curl -q "${auth[@]}" "$base/api/v2/rules/test" --json @- <<< "${payload:?}"` | 必填 alert, alertType, ruleType, condition, evaluation, schemaVersion, notificationSettings |
| 测试渠道 | `curl -q "${auth[@]}" "$base/api/v2/notification_channels/test" --json @- <<< "${payload:?}"` | 必填 config |

## 删除与撤销

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 删除告警规则 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/rules/${id:?}"` | — |
| 删除通知渠道 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/notification_channels/${id:?}"` | — |
| 删除告警路由 | `curl -q "${auth[@]}" -X DELETE "$base/api/v1/route_policies/${id:?}"` | — |
| 删除维护窗口 | `curl -q "${auth[@]}" -X DELETE "$base/api/v1/downtime_schedules/${id:?}"` | — |
| 删除规则列表视图 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/rule_views/${id:?}"` | — |

## 暂停或恢复一条规则

先从 v3 列表取目标规则 ID，读取 v2 详情，核对名称和原状态。按[告警规则迁移说明](https://signoz.io/docs/alerts-management/migrate-alert-rules-schema-v1-to-v2alpha1/)用 PATCH 只改变指定字段。暂停用 true，恢复用 false。执行后重新 GET 核对 disabled。

```bash
payload='{"disabled":true}'
curl -q "${auth[@]}" -X PATCH "$base/api/v2/rules/${id:?}" --json @- <<< "${payload:?}"
```

## 请求体索引

| 方法与路径 | OpenAPI 类型 |
| --- | --- |
| `PATCH /api/v2/rules/{id}` | `RuletypesPostableRule` |
| `PUT /api/v2/rules/{id}` | `RuletypesPostableRule` |
| `POST /api/v2/rules` | `RuletypesPostableRule` |
| `POST /api/v2/notification_channels` | `AlertmanagertypesPostableNotificationChannel` |
| `PUT /api/v2/notification_channels/{id}` | `AlertmanagertypesUpdatableNotificationChannel` |
| `POST /api/v1/route_policies` | `AlertmanagertypesPostableRoutePolicy` |
| `PUT /api/v1/route_policies/{id}` | `AlertmanagertypesPostableRoutePolicy` |
| `POST /api/v1/downtime_schedules` | `AlertmanagertypesPostablePlannedMaintenance` |
| `PUT /api/v1/downtime_schedules/{id}` | `AlertmanagertypesPostablePlannedMaintenance` |
| `POST /api/v2/rule_views` | `RuletypesPostableRuleView` |
| `PUT /api/v2/rule_views/{id}` | `RuletypesPostableRuleView` |
| `POST /api/v2/rules/test` | `RuletypesPostableRule` |
| `POST /api/v2/notification_channels/test` | `AlertmanagertypesTestableNotificationChannel` |
