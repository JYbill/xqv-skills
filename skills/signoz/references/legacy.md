# 旧版接口

先读[模板约定](http-api.md#扩展模板约定)。这些操作已被 v0.155.0 标为 deprecated。优先使用 v2 notification_channels、cloud_integrations、gateway/ingestion_limits 和 v4 licenses。旧版告警与仪表盘列表已移除，见 [现行列表](http-api.md#告警规则与仪表盘)。

## 查询

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 通知渠道 | `curl -q "${auth[@]}" "$base/api/v1/channels"` | — |
| 通知渠道 | `curl -q "${auth[@]}" "$base/api/v1/channels/${id:?}"` | — |
| 密钥限额 | `curl -q "${auth[@]}" "$base/api/v2/gateway/ingestion_keys/${key_id:?}/limits"` | — |

## 修改与外部操作

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 创建通知渠道 | `curl -q "${auth[@]}" "$base/api/v1/channels" --json @- <<< "${payload:?}"` | 必填 name |
| 更新通知渠道 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/channels/${id:?}" --json @- <<< "${payload:?}"` | 字段 discord_configs, email_configs, googlechat_configs, incidentio_configs, jira_configs, jsmops_configs, mattermost_configs, msteams_configs, msteamsv2_configs, name, opsgenie_configs, pagerduty_configs, pushover_configs, rocketchat_configs, slack_configs, sns_configs, telegram_configs, victorops_configs, webex_configs, webhook_configs, wechat_configs |
| Agent 上报状态 | `curl -q "${auth[@]}" "$base/api/v1/cloud-integrations/${cloud_provider:?}/agent-check-in" --json @- <<< "${payload:?}"` | 必填 data |
| 创建密钥限额 | `curl -q "${auth[@]}" "$base/api/v2/gateway/ingestion_keys/${key_id:?}/limits" --json @- <<< "${payload:?}"` | 字段 config, signal, tags |
| 局部更新密钥限额 | `curl -q "${auth[@]}" -X PATCH "$base/api/v2/gateway/ingestion_keys/limits/${limit_id:?}" --json @- <<< "${payload:?}"` | 必填 config |
| 激活许可证 | `curl -q "${auth[@]}" "$base/api/v3/licenses" --json @- <<< "${payload:?}"` | 字段 key |
| 刷新许可证 | `curl -q "${auth[@]}" -X PUT "$base/api/v3/licenses"` | — |

## 发送测试通知

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 测试渠道 | `curl -q "${auth[@]}" "$base/api/v1/channels/test" --json @- <<< "${payload:?}"` | 字段 discord_configs, email_configs, googlechat_configs, incidentio_configs, jira_configs, jsmops_configs, mattermost_configs, msteams_configs, msteamsv2_configs, name, opsgenie_configs, pagerduty_configs, pushover_configs, rocketchat_configs, slack_configs, sns_configs, telegram_configs, victorops_configs, webex_configs, webhook_configs, wechat_configs |
| 测试渠道 | `curl -q "${auth[@]}" "$base/api/v1/testChannel" --json @- <<< "${payload:?}"` | 字段 discord_configs, email_configs, googlechat_configs, incidentio_configs, jira_configs, jsmops_configs, mattermost_configs, msteams_configs, msteamsv2_configs, name, opsgenie_configs, pagerduty_configs, pushover_configs, rocketchat_configs, slack_configs, sns_configs, telegram_configs, victorops_configs, webex_configs, webhook_configs, wechat_configs |

## 删除与撤销

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 删除通知渠道 | `curl -q "${auth[@]}" -X DELETE "$base/api/v1/channels/${id:?}"` | — |
| 删除密钥限额 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/gateway/ingestion_keys/limits/${limit_id:?}"` | — |

## 请求体索引

| 方法与路径 | OpenAPI 类型 |
| --- | --- |
| `POST /api/v1/channels` | `AlertmanagertypesPostableChannel` |
| `PUT /api/v1/channels/{id}` | `AlertmanagertypesReceiver` |
| `POST /api/v1/cloud-integrations/{cloud_provider}/agent-check-in` | `CloudintegrationtypesPostableAgentCheckIn` |
| `POST /api/v2/gateway/ingestion_keys/{keyId}/limits` | `GatewaytypesDeprecatedPostableIngestionKeyLimit` |
| `PATCH /api/v2/gateway/ingestion_keys/limits/{limitId}` | `GatewaytypesUpdatableIngestionKeyLimit` |
| `POST /api/v3/licenses` | `LicensetypesPostableLicense` |
| `POST /api/v1/channels/test` | `AlertmanagertypesReceiver` |
| `POST /api/v1/testChannel` | `AlertmanagertypesReceiver` |
