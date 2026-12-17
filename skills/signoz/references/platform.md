# 平台与集成

先读[模板约定](http-api.md#扩展模板约定)。云集成、Zeus、订阅和许可证可能受版本、部署方式和权限限制。读取云凭据时避免把响应打印到终端。健康检查不证明服务账号有数据访问权限。

## 查询

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 健康状态 | `curl -q -fsS "$base/api/v2/healthz"` | — |
| 存活状态 | `curl -q -fsS "$base/api/v2/livez"` | — |
| 就绪状态 | `curl -q -fsS "$base/api/v2/readyz"` | — |
| 全局配置 | `curl -q "${auth[@]}" "$base/api/v1/global/config"` | — |
| 实例统计 | `curl -q "${auth[@]}" "$base/api/v1/stats"` | — |
| 功能开关 | `curl -q "${auth[@]}" "$base/api/v2/features"` | — |
| 云账号列表 | `curl -q "${auth[@]}" "$base/api/v1/cloud_integrations/${cloud_provider:?}/accounts"` | — |
| 云账号详情 | `curl -q "${auth[@]}" "$base/api/v1/cloud_integrations/${cloud_provider:?}/accounts/${id:?}"` | — |
| 云账号服务 | `curl -q "${auth[@]}" "$base/api/v1/cloud_integrations/${cloud_provider:?}/accounts/${id:?}/services"` | — |
| 云服务配置 | `curl -q "${auth[@]}" "$base/api/v1/cloud_integrations/${cloud_provider:?}/accounts/${id:?}/services/${service_id:?}"` | — |
| 云凭据 | `curl -q "${auth[@]}" "$base/api/v1/cloud_integrations/${cloud_provider:?}/credentials" --no-clobber -o "${output:?}"` | 受控文件 |
| 云服务 | `curl -q "${auth[@]}" "$base/api/v1/cloud_integrations/${cloud_provider:?}/services"` | — |
| 云服务详情 | `curl -q "${auth[@]}" "$base/api/v1/cloud_integrations/${cloud_provider:?}/services/${service_id:?}"` | — |
| 订阅 | `curl -q "${auth[@]}" "$base/api/v1/subscriptions"` | — |
| Zeus 主机 | `curl -q "${auth[@]}" "$base/api/v2/zeus/hosts"` | — |
| 许可证列表 | `curl -q "${auth[@]}" "$base/api/v4/licenses"` | — |
| 许可证详情 | `curl -q "${auth[@]}" "$base/api/v4/licenses/${id:?}"` | — |
| 有效许可证 | `curl -q "${auth[@]}" "$base/api/v4/licenses/active"` | — |

## 修改与外部操作

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 创建云账号 | `curl -q "${auth[@]}" "$base/api/v1/cloud_integrations/${cloud_provider:?}/accounts" --json @- <<< "${payload:?}"` | 必填 config, credentials |
| 更新云账号 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/cloud_integrations/${cloud_provider:?}/accounts/${id:?}" --json @- <<< "${payload:?}"` | 必填 config |
| 更新云服务配置 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/cloud_integrations/${cloud_provider:?}/accounts/${id:?}/services/${service_id:?}" --json @- <<< "${payload:?}"` | 必填 config |
| Agent 上报状态 | `curl -q "${auth[@]}" "$base/api/v1/cloud_integrations/${cloud_provider:?}/accounts/check_in" --json @- <<< "${payload:?}"` | 必填 data |
| 创建订阅 | `curl -q "${auth[@]}" "$base/api/v1/subscriptions" --json @- <<< "${payload:?}"` | 必填 url |
| 更新订阅 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/subscriptions" --json @- <<< "${payload:?}"` | 必填 url |
| 更新 Zeus 主机 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/zeus/hosts" --json @- <<< "${payload:?}"` | 必填 name |
| 更新 Zeus 资料 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/zeus/profiles" --json @- <<< "${payload:?}"` | 必填 uses_otel, has_existing_observability_tool, existing_observability_tool, reasons_for_interest_in_signoz, logs_scale_per_day_in_gb, number_of_services, number_of_hosts, where_did_you_discover_signoz, timeline_for_migrating_to_signoz |
| 激活许可证 | `curl -q "${auth[@]}" "$base/api/v4/licenses" --json @- <<< "${payload:?}"` | 字段 key |
| 刷新许可证 | `curl -q "${auth[@]}" -X PUT "$base/api/v4/licenses/${id:?}"` | — |

## 删除与撤销

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 删除云账号 | `curl -q "${auth[@]}" -X DELETE "$base/api/v1/cloud_integrations/${cloud_provider:?}/accounts/${id:?}"` | — |
| 删除许可证 | `curl -q "${auth[@]}" -X DELETE "$base/api/v4/licenses/${id:?}"` | — |

## 请求体索引

| 方法与路径 | OpenAPI 类型 |
| --- | --- |
| `POST /api/v1/cloud_integrations/{cloud_provider}/accounts` | `CloudintegrationtypesPostableAccount` |
| `PUT /api/v1/cloud_integrations/{cloud_provider}/accounts/{id}` | `CloudintegrationtypesUpdatableAccount` |
| `PUT /api/v1/cloud_integrations/{cloud_provider}/accounts/{id}/services/{service_id}` | `CloudintegrationtypesUpdatableService` |
| `POST /api/v1/cloud_integrations/{cloud_provider}/accounts/check_in` | `CloudintegrationtypesPostableAgentCheckIn` |
| `POST /api/v1/subscriptions` | `SubscriptiontypesPostableSubscription` |
| `PUT /api/v1/subscriptions` | `SubscriptiontypesPostableSubscription` |
| `PUT /api/v2/zeus/hosts` | `ZeustypesPostableHost` |
| `PUT /api/v2/zeus/profiles` | `ZeustypesPostableProfile` |
| `POST /api/v4/licenses` | `LicensetypesPostableLicense` |
