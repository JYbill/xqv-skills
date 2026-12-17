# 采集与数据处理

先读[模板约定](http-api.md#扩展模板约定)。只有部署了相应网关和功能时才能使用上报密钥与限额。创建上报密钥不会自动让普通 OTLP 接收器开启鉴权。新增索引先用 dryRun，映射规则先用脱敏样本测试。

## 查询

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 上报密钥列表 | `curl -q "${auth[@]}" "$base/api/v2/gateway/ingestion_keys"` | 可选 page, per_page |
| 上报密钥详情 | `curl -q "${auth[@]}" "$base/api/v2/gateway/ingestion_keys/${key_id:?}"` | — |
| 搜索密钥 | `curl -q "${auth[@]}" "$base/api/v2/gateway/ingestion_keys/search" --url-query "name=${name:?}"` | 可选 page, per_page |
| 上报限额 | `curl -q "${auth[@]}" "$base/api/v2/gateway/ingestion_limits/${limit_id:?}"` | — |
| 字段提升 | `curl -q "${auth[@]}" "$base/api/v1/promoted_paths"` | 可选 signal, context, promoted, indexes |
| 映射组 | `curl -q "${auth[@]}" "$base/api/v1/span_mapper_groups"` | 可选 enabled |
| Span 映射 | `curl -q "${auth[@]}" "$base/api/v1/span_mapper_groups/${group_id:?}/span_mappers"` | — |
| 测试映射 | `curl -q "${auth[@]}" "$base/api/v1/span_mapper_groups/test" --json @- <<< "${payload:?}"` | 必填 spans, groups |

## 修改与外部操作

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 创建上报密钥 | `curl -q "${auth[@]}" "$base/api/v2/gateway/ingestion_keys" --json @- <<< "${payload:?}" --no-clobber -o "${output:?}"` | 必填 name。受控文件 |
| 局部更新上报密钥 | `curl -q "${auth[@]}" -X PATCH "$base/api/v2/gateway/ingestion_keys/${key_id:?}" --json @- <<< "${payload:?}"` | 必填 name |
| 创建上报限额 | `curl -q "${auth[@]}" "$base/api/v2/gateway/ingestion_limits" --json @- <<< "${payload:?}"` | 必填 keyId |
| 局部更新上报限额 | `curl -q "${auth[@]}" -X PATCH "$base/api/v2/gateway/ingestion_limits/${limit_id:?}" --json @- <<< "${payload:?}"` | 必填 config |
| 提升字段 | `curl -q "${auth[@]}" "$base/api/v1/promoted_paths" --json @- <<< "${payload:?}"` | 数组元素 signal, context, path |
| 创建物化路径索引 | `curl -q "${auth[@]}" "$base/api/v1/promoted_paths/materialized" --json @- <<< '{"signal":"logs","dryRun":true}'` | 仅预览 |
| 创建映射组 | `curl -q "${auth[@]}" "$base/api/v1/span_mapper_groups" --json @- <<< "${payload:?}"` | 必填 name, condition |
| 局部更新映射组 | `curl -q "${auth[@]}" -X PATCH "$base/api/v1/span_mapper_groups/${group_id:?}" --json @- <<< "${payload:?}"` | 字段 condition, enabled, name |
| 创建 Span 映射 | `curl -q "${auth[@]}" "$base/api/v1/span_mapper_groups/${group_id:?}/span_mappers" --json @- <<< "${payload:?}"` | 必填 name, fieldContext, config |
| 局部更新 Span 映射 | `curl -q "${auth[@]}" -X PATCH "$base/api/v1/span_mapper_groups/${group_id:?}/span_mappers/${mapper_id:?}" --json @- <<< "${payload:?}"` | 字段 config, enabled, fieldContext |

## 删除与撤销

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 删除上报密钥 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/gateway/ingestion_keys/${key_id:?}"` | — |
| 删除上报限额 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/gateway/ingestion_limits/${limit_id:?}"` | — |
| 删除映射组 | `curl -q "${auth[@]}" -X DELETE "$base/api/v1/span_mapper_groups/${group_id:?}"` | — |
| 删除 Span 映射 | `curl -q "${auth[@]}" -X DELETE "$base/api/v1/span_mapper_groups/${group_id:?}/span_mappers/${mapper_id:?}"` | — |

## 请求体索引

| 方法与路径 | OpenAPI 类型 |
| --- | --- |
| `POST /api/v1/span_mapper_groups/test` | `SpantypesPostableSpanMapperTest` |
| `POST /api/v2/gateway/ingestion_keys` | `GatewaytypesPostableIngestionKey` |
| `PATCH /api/v2/gateway/ingestion_keys/{keyId}` | `GatewaytypesPostableIngestionKey` |
| `POST /api/v2/gateway/ingestion_limits` | `GatewaytypesPostableIngestionKeyLimit` |
| `PATCH /api/v2/gateway/ingestion_limits/{limitId}` | `GatewaytypesUpdatableIngestionKeyLimit` |
| `POST /api/v1/promoted_paths` | `PromotetypesPromotePath[]` |
| `POST /api/v1/span_mapper_groups` | `SpantypesPostableSpanMapperGroup` |
| `PATCH /api/v1/span_mapper_groups/{groupId}` | `SpantypesUpdatableSpanMapperGroup` |
| `POST /api/v1/span_mapper_groups/{groupId}/span_mappers` | `SpantypesPostableSpanMapper` |
| `PATCH /api/v1/span_mapper_groups/{groupId}/span_mappers/{mapperId}` | `SpantypesUpdatableSpanMapper` |
