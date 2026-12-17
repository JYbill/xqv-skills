# 数据查询与导出

先读[模板约定](http-api.md#扩展模板约定)。按 Trace ID 排查时先看 summary 和 highlights，再按需查 spans。用 ancestors 追溯上游，children 查直接子节点，descendants 查整棵子树。thread 用于 AI 会话。按需选择 view，例如 error_origins。查询条件示例见 [日常查询](http-api.md#调用链与慢操作)。

导出前先核对时间范围和字段。将 raw 查询的 JSON 作为请求体，format 可选 csv 或 jsonl。文件放在用户指定的受控路径，避免覆盖已有文件。Prometheus 兼容接口的时间用 Unix 秒或 RFC3339。

## 查询

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 字段名 | `curl -q "${auth[@]}" "$base/api/v1/fields/keys" --url-query "signal=logs"` | 可选 source, limit, startUnixMilli, endUnixMilli, fieldContext, fieldDataType, metricName, metricNamespace, searchText |
| 字段值 | `curl -q "${auth[@]}" "$base/api/v1/fields/values" --url-query "signal=logs" --url-query "name=service.name"` | 可选 source, limit, startUnixMilli, endUnixMilli, fieldContext, fieldDataType, metricName, metricNamespace, searchText, existingQuery |
| 范围查询 | `curl -q "${auth[@]}" "$base/api/v5/query_range" --json @- <<< "${payload:?}"` | 查询 JSON |
| 查询预览 | `curl -q "${auth[@]}" "$base/api/v5/query_range/preview" --json @- <<< "${payload:?}"` | 查询 JSON。可选 verbose |
| 替换变量 | `curl -q "${auth[@]}" "$base/api/v5/substitute_vars" --json @- <<< "${payload:?}"` | 查询 JSON |
| 原始数据导出 | `curl -q "${auth[@]}" "$base/api/v1/export_raw_data" --url-query "format=jsonl" --json @- <<< "${payload:?}" --no-clobber -o "${output:?}"` | 查询 JSON。受控文件 |
| Trace 聚合 | `curl -q "${auth[@]}" "$base/api/v1/traces/${trace_id:?}/aggregations" --json @- <<< '{"aggregations":[{"aggregation":"span_count","field":{"name":"service.name"}}]}'` | — |
| Trace 重点 | `curl -q "${auth[@]}" "$base/api/v1/traces/${trace_id:?}/highlights"` | 可选 views, limit |
| Span 列表 | `curl -q "${auth[@]}" "$base/api/v1/traces/${trace_id:?}/spans" --url-query "limit=20"` | 可选 view, query, selectFields, offset |
| 单个 Span | `curl -q "${auth[@]}" "$base/api/v1/traces/${trace_id:?}/spans/${span_id:?}"` | — |
| 上游 Span | `curl -q "${auth[@]}" "$base/api/v1/traces/${trace_id:?}/spans/${span_id:?}/ancestors"` | 可选 view, query, selectFields, offset, limit |
| 直接子 Span | `curl -q "${auth[@]}" "$base/api/v1/traces/${trace_id:?}/spans/${span_id:?}/children"` | 可选 view, query, selectFields, offset, limit |
| 全部下游 Span | `curl -q "${auth[@]}" "$base/api/v1/traces/${trace_id:?}/spans/${span_id:?}/descendants"` | 可选 view, query, selectFields, offset, limit |
| Trace 摘要 | `curl -q "${auth[@]}" "$base/api/v1/traces/${trace_id:?}/summary"` | — |
| 会话线程 | `curl -q "${auth[@]}" "$base/api/v1/traces/${trace_id:?}/thread"` | 可选 limit, after, before, spanId |
| 火焰图 | `curl -q "${auth[@]}" "$base/api/v3/traces/${trace_id:?}/flamegraph" --json @- <<< '{}'` | — |
| 瀑布图 | `curl -q "${auth[@]}" "$base/api/v4/traces/${trace_id:?}/waterfall" --json @- <<< '{}'` | — |
| PromQL 即时查询 | `curl -q "${auth[@]}" "$base/prometheus/api/v1/query" --url-query "query=${promql:?}"` | 可选 time, timeout, stats |
| PromQL 即时查询 | `curl -q "${auth[@]}" -X POST "$base/prometheus/api/v1/query" --url-query "query=${promql:?}"` | 可选 time, timeout, stats |
| PromQL 区间查询 | `curl -q "${auth[@]}" "$base/prometheus/api/v1/query_range" --url-query "query=${promql:?}" --url-query "start=$((start_ms / 1000))" --url-query "end=$((end_ms / 1000))" --url-query "step=60"` | 可选 timeout, stats |
| PromQL 区间查询 | `curl -q "${auth[@]}" -X POST "$base/prometheus/api/v1/query_range" --url-query "query=${promql:?}" --url-query "start=$((start_ms / 1000))" --url-query "end=$((end_ms / 1000))" --url-query "step=60"` | 可选 timeout, stats |
| AI 字段名 | `curl -q "${auth[@]}" "$base/api/v1/ai_observability/fields/keys"` | 可选 searchText, fieldContext, fieldDataType, startUnixMilli, endUnixMilli, limit |
| AI 字段值 | `curl -q "${auth[@]}" "$base/api/v1/ai_observability/fields/values" --url-query "name=service.name"` | 可选 searchText, fieldContext, fieldDataType, startUnixMilli, endUnixMilli, limit, existingQuery |
| 未匹配模型 | `curl -q "${auth[@]}" "$base/api/v1/llm_pricing_rules/unmapped_models"` | — |
| 模型定价 | `curl -q "${auth[@]}" "$base/api/v1/llm_pricing_rules"` | 可选 offset, limit, q, isOverride |
| 模型定价 | `curl -q "${auth[@]}" "$base/api/v1/llm_pricing_rules/${id:?}"` | — |

## 修改与外部操作

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 写入模型定价 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/llm_pricing_rules" --json @- <<< "${payload:?}"` | 必填 rules |

## 删除与撤销

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 删除模型定价 | `curl -q "${auth[@]}" -X DELETE "$base/api/v1/llm_pricing_rules/${id:?}"` | — |

## 请求体索引

| 方法与路径 | OpenAPI 类型 |
| --- | --- |
| `POST /api/v5/query_range` | `Querybuildertypesv5QueryRangeRequest` |
| `POST /api/v5/query_range/preview` | `Querybuildertypesv5QueryRangeRequest` |
| `POST /api/v5/substitute_vars` | `Querybuildertypesv5QueryRangeRequest` |
| `POST /api/v1/export_raw_data` | `Querybuildertypesv5QueryRangeRequest` |
| `PUT /api/v1/llm_pricing_rules` | `LlmpricingruletypesUpdatableLLMPricingRules` |
