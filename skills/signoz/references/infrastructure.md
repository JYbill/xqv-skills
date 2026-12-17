# 主机与指标

先读[模板约定](http-api.md#扩展模板约定)。主机与 Kubernetes 列表复用同一时间窗口。主机指标返回 -1 表示缺数据。容器级 Docker 监控用 [指标查询](http-api.md#指标)，不要套用 Kubernetes 接口。修改指标元数据前先查原值。减少时序数量的规则会改变后续采集结果，先用 preview 估算影响。

## 查询

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 采集检查 | `curl -q "${auth[@]}" "$base/api/v2/infra_monitoring/checks" --url-query "type=hosts"` | — |
| 集群 | `curl -q "${auth[@]}" "$base/api/v2/infra_monitoring/clusters" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"offset\":0}"` | — |
| DaemonSet | `curl -q "${auth[@]}" "$base/api/v2/infra_monitoring/daemonsets" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"offset\":0}"` | — |
| Deployment | `curl -q "${auth[@]}" "$base/api/v2/infra_monitoring/deployments" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"offset\":0}"` | — |
| 主机 | `curl -q "${auth[@]}" "$base/api/v2/infra_monitoring/hosts" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"offset\":0}"` | — |
| Job | `curl -q "${auth[@]}" "$base/api/v2/infra_monitoring/jobs" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"offset\":0}"` | — |
| 容器 | `curl -q "${auth[@]}" "$base/api/v2/infra_monitoring/kube_containers" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"offset\":0}"` | — |
| 命名空间 | `curl -q "${auth[@]}" "$base/api/v2/infra_monitoring/namespaces" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"offset\":0}"` | — |
| 节点 | `curl -q "${auth[@]}" "$base/api/v2/infra_monitoring/nodes" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"offset\":0}"` | — |
| Pod | `curl -q "${auth[@]}" "$base/api/v2/infra_monitoring/pods" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"offset\":0}"` | — |
| PVC | `curl -q "${auth[@]}" "$base/api/v2/infra_monitoring/pvcs" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"offset\":0}"` | — |
| StatefulSet | `curl -q "${auth[@]}" "$base/api/v2/infra_monitoring/statefulsets" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"offset\":0}"` | — |
| 指标名称 | `curl -q "${auth[@]}" "$base/api/v2/metrics" --url-query "limit=20"` | 可选 start, end, searchText, source |
| 关联告警 | `curl -q "${auth[@]}" "$base/api/v2/metrics/alerts" --url-query "metricName=${metric:?}"` | — |
| 指标属性 | `curl -q "${auth[@]}" "$base/api/v2/metrics/attributes" --url-query "metricName=${metric:?}"` | 可选 start, end |
| 指标概览 | `curl -q "${auth[@]}" "$base/api/v2/metrics/highlights" --url-query "metricName=${metric:?}"` | — |
| 原始指标点 | `curl -q "${auth[@]}" "$base/api/v2/metrics/inspect" --json @- <<< "${payload:?}"` | 必填 metricName, start, end |
| 指标元数据 | `curl -q "${auth[@]}" "$base/api/v2/metrics/metadata" --url-query "metricName=${metric:?}"` | — |
| 接入状态 | `curl -q "${auth[@]}" "$base/api/v2/metrics/onboarding"` | — |
| 指标统计 | `curl -q "${auth[@]}" "$base/api/v2/metrics/stats" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"offset\":0}"` | — |
| 指标占比 | `curl -q "${auth[@]}" "$base/api/v2/metrics/treemap" --json @- <<< "{\"start\":$start_ms,\"end\":$end_ms,\"limit\":20,\"mode\":\"samples\"}"` | — |
| 关联仪表盘 | `curl -q "${auth[@]}" "$base/api/v3/metrics/dashboards" --url-query "metricName=${metric:?}"` | — |
| 指标缩减规则列表 | `curl -q "${auth[@]}" "$base/api/v2/metric_reduction_rules"` | 可选 orderBy, order, search, metricName, offset, limit |
| 指标缩减规则详情 | `curl -q "${auth[@]}" "$base/api/v2/metric_reduction_rules/${id:?}"` | — |
| 规则预览 | `curl -q "${auth[@]}" "$base/api/v2/metric_reduction_rules/preview" --json @- <<< "${payload:?}"` | 必填 metricName, matchType, labels |
| 缩减统计 | `curl -q "${auth[@]}" "$base/api/v2/metric_reduction_rules/stats"` | — |
| 缩减时序 | `curl -q "${auth[@]}" "$base/api/v2/metric_reduction_rules/timeseries"` | — |

## 修改与外部操作

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 更新指标元数据 | `curl -q "${auth[@]}" "$base/api/v2/metrics/metadata" --json @- <<< "${payload:?}"` | 必填 metricName, type, description, unit, temporality, isMonotonic |
| 创建指标缩减规则 | `curl -q "${auth[@]}" "$base/api/v2/metric_reduction_rules" --json @- <<< "${payload:?}"` | 必填 metricName, matchType, labels |
| 更新指标缩减规则 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/metric_reduction_rules/${id:?}" --json @- <<< "${payload:?}"` | 必填 matchType, labels |

## 删除与撤销

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 删除指标缩减规则 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/metric_reduction_rules/${id:?}"` | — |

## 查看指标原始采样点

当趋势图经过聚合后看不清尖峰时，先缩短查询窗口，再取原始点。指标名从当前实例的指标列表中选取。

```bash
payload="{\"metricName\":\"container.cpu.utilization\",\"start\":$start_ms,\"end\":$end_ms}"
curl -q "${auth[@]}" "$base/api/v2/metrics/inspect" --json @- <<< "${payload:?}"
```

## 请求体索引

| 方法与路径 | OpenAPI 类型 |
| --- | --- |
| `POST /api/v2/metrics/inspect` | `MetricsexplorertypesInspectMetricsRequest` |
| `POST /api/v2/metric_reduction_rules/preview` | `MetricreductionruletypesPostableReductionRulePreview` |
| `POST /api/v2/metrics/metadata` | `MetricsexplorertypesUpdateMetricMetadataRequest` |
| `POST /api/v2/metric_reduction_rules` | `MetricreductionruletypesPostableReductionRule` |
| `PUT /api/v2/metric_reduction_rules/{id}` | `MetricreductionruletypesUpdatableReductionRule` |
