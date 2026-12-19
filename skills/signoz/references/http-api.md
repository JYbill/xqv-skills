# SigNoz HTTP API

## 环境与认证

在当前项目根目录的同一个 Bash 会话中执行。使用 curl 8.3 及以上版本，只有补读配置时才需要 mise。确认目标地址与密钥属于同一实例，避免把已有密钥发给其他环境。地址用 Web 根地址，去掉 `/home` 和 `/api`。优先使用 HTTPS，HTTP 仅限可信内网。

当前环境已提供变量时跳过对应赋值。以下 `mise set` 只给变量名，读取已信任项目的 `[env]`，不要追加 `=值`。缺少配置时只报告缺少的变量名。禁止打印密钥、开启命令追踪、使用 curl 详细日志或跟随重定向。

```bash
set +x
SIGNOZ_URL=${SIGNOZ_URL:-$(mise set --file ./mise.toml SIGNOZ_URL)}
SIGNOZ_API_KEY=${SIGNOZ_API_KEY:-$(mise set --file ./mise.toml SIGNOZ_API_KEY)}
: "${SIGNOZ_URL:?缺少 SIGNOZ_URL}" "${SIGNOZ_API_KEY:?缺少 SIGNOZ_API_KEY}"
export SIGNOZ_API_KEY
base=${SIGNOZ_URL%/}
auth=(-sS --fail-with-body --connect-timeout 5 --max-time 30 --variable %SIGNOZ_API_KEY --expand-header 'SIGNOZ-API-KEY: {{SIGNOZ_API_KEY}}' -H 'Accept: application/json')
curl -q "${auth[@]}" -w '\nHTTP %{http_code} %{content_type}\n' "$base/api/v1/service_accounts/me"
```

密钥由 curl 从环境读取，不出现在命令参数中。使用 [Service Accounts → Keys](https://signoz.io/docs/manage/administrator-guide/iam/service-accounts/) 生成的密钥。查询优先用只读角色，管理操作仅使用具备相应权限的账号。身份和目标匹配后再查数据。401 检查密钥及有效期，403 检查角色。返回 HTML 或重定向时先查地址、代理和 API 版本，不能只看 HTTP 200。需要区分服务故障与认证问题时可匿名检查：

```bash
curl -q -fsS --max-time 5 "$base/api/v1/health"
curl -q -fsS --max-time 5 "$base/api/v1/version"
```

### 公共时间范围

以下查询共用这组变量。指定时间时用 Unix 毫秒时间戳替换起止值，按用户时区解释日期。长时间排查前刷新时间窗口。

```bash
end_ms=$(( $(date +%s) * 1000 ))
start_ms=$(( end_ms - 30 * 60 * 1000 ))
query="$base/api/v5/query_range"
```

## 服务与字段

服务概览用纳秒，下面给毫秒值追加 6 个零。字段查询用 `--data-urlencode`，按需把 `logs` 改为 `traces`。只采集容器日志时，日志里的服务名可能不在 APM 列表中。

```bash
curl -q "${auth[@]}" "$base/api/v1/services" --json @- <<JSON
{"start":${start_ms}000000,"end":${end_ms}000000,"tags":[]}
JSON

curl -q "${auth[@]}" -G "$base/api/v1/fields/keys" --data-urlencode 'signal=logs'
curl -q "${auth[@]}" -G "$base/api/v1/fields/values" \
  --data-urlencode 'signal=logs' --data-urlencode 'name=service.name'
```

## 日志

按原生 ID 查询时用 `log.trace_id` 和 `log.span_id`。按 Trace 查看全部日志时先不加 Span 条件，避免漏掉只有 Trace ID 的访问日志。详见[双向核对](troubleshooting.md#日志与链路双向核对)。配置提取规则见[日志管道](logs-pipelines.md)。

查指定服务最近 20 条错误日志。把示例中的 `api` 换成实际服务名。Docker 日志没有解析出级别时，改用 `body ILIKE '%error%'` 排查，关键词命中不等于错误级别。替换条件时按查询语法及 JSON 分别转义，避免将原始日志或用户输入直接拼进命令。

```bash
curl -q "${auth[@]}" "$query" --json @- <<JSON
{"start":$start_ms,"end":$end_ms,"requestType":"raw",
 "compositeQuery":{"queries":[{"type":"builder_query","spec":{
   "name":"A","signal":"logs","limit":20,
   "filter":{"expression":"service.name = 'api' AND severity_text IN ('ERROR','FATAL')"},
   "order":[{"key":{"name":"timestamp"},"direction":"desc"}]
 }}]}}
JSON
```

统计每个服务的错误日志条数。聚合由 SigNoz 完成，避免只统计第一页。

```bash
curl -q "${auth[@]}" "$query" --json @- <<JSON
{"start":$start_ms,"end":$end_ms,"requestType":"scalar",
 "compositeQuery":{"queries":[{"type":"builder_query","spec":{
   "name":"A","signal":"logs","filter":{"expression":"severity_text IN ('ERROR','FATAL')"},
   "aggregations":[{"expression":"count()"}],"groupBy":[{"name":"service.name"}]
 }}]}}
JSON
```

## 调用链与慢操作

操作名用 `span.name`。字段同名时先查看响应的 `data.warning`，并按[字段上下文](troubleshooting.md#字段上下文)区分原生字段和自定义属性。

查询超过 500 毫秒的 MySQL Span。`duration_nano` 是纳秒，记录客户端观察到的调用耗时。先核对实际属性，旧版埋点可能使用 `db.system`。查异常可改为 `has_error = true`。

```bash
curl -q "${auth[@]}" "$query" --json @- <<JSON
{"start":$start_ms,"end":$end_ms,"requestType":"raw",
 "compositeQuery":{"queries":[{"type":"builder_query","spec":{
   "name":"A","signal":"traces","limit":20,
   "filter":{"expression":"db.system.name = 'mysql' AND duration_nano > 500000000"},
   "order":[{"key":{"name":"duration_nano"},"direction":"desc"}]
 }}]}}
JSON
```

按 Trace ID 查跨服务调用。替换示例 ID，不再按服务筛选。命中上限或缺少父 Span 时，扩大时间范围或调整上限再核对。并发和嵌套 Span 的耗时不能直接相加。

```bash
curl -q "${auth[@]}" "$query" --json @- <<JSON
{"start":$start_ms,"end":$end_ms,"requestType":"raw",
 "compositeQuery":{"queries":[{"type":"builder_query","spec":{
   "name":"A","signal":"traces","limit":200,
   "filter":{"expression":"span.trace_id = '0123456789abcdef0123456789abcdef'"},
   "order":[{"key":{"name":"timestamp"},"direction":"asc"}]
 }}]}}
JSON
```

按服务统计某个操作的次数、P95 和 P99。把 `rpc.schedule` 换成实际 Span 名称。分析 BullMQ RPC 总耗时时，要选覆盖发起到收到结果的调用方 Span。只看 Worker 执行时间会遗漏排队和返回耗时。

```bash
curl -q "${auth[@]}" "$query" --json @- <<JSON
{"start":$start_ms,"end":$end_ms,"requestType":"scalar",
 "compositeQuery":{"queries":[{"type":"builder_query","spec":{
   "name":"A","signal":"traces","filter":{"expression":"span.name = 'rpc.schedule'"},
   "aggregations":[{"expression":"count()"},{"expression":"p95(duration_nano)"},{"expression":"p99(duration_nano)"}],
   "groupBy":[{"name":"service.name"}]
 }}]}}
JSON
```

## 指标

按主机和容器查看 CPU 使用率，每 60 秒取平均值。`stepInterval` 单位为秒。查看累计读写字节的每秒速率时，换成对应的单调累计指标，使用 `rate` 做时间聚合，按需要用 `sum` 合并设备。

```bash
curl -q "${auth[@]}" "$query" --json @- <<JSON
{"start":$start_ms,"end":$end_ms,"requestType":"time_series",
 "compositeQuery":{"queries":[{"type":"builder_query","spec":{
   "name":"A","signal":"metrics","stepInterval":60,
   "aggregations":[{"metricName":"container.cpu.utilization","timeAggregation":"avg","spaceAggregation":"avg"}],
   "groupBy":[{"name":"host.name"},{"name":"container.name"}]
 }}]}}
JSON
```

## 告警规则与仪表盘

规则列表返回摘要。按 `limit` 和 `offset` 翻页，查定义时用列表中的 ID。规则列表不代表当前触发的告警。以下详情命令将示例 ID 替换后再执行。

```bash
curl -q "${auth[@]}" -G "$base/api/v3/rules" --data-urlencode 'limit=50' --data-urlencode 'offset=0'
curl -q "${auth[@]}" "$base/api/v2/rules/RULE_ID"
curl -q "${auth[@]}" "$base/api/v2/dashboards"
curl -q "${auth[@]}" "$base/api/v2/dashboards/DASHBOARD_ID"
```

## 官方参考

[日志查询](https://signoz.io/docs/logs-management/logs-api/overview/) · [Trace 请求体](https://signoz.io/docs/traces-management/trace-api/payload-model/) · [指标查询](https://signoz.io/docs/metrics-management/query-range-api/) · [告警接口迁移](https://signoz.io/docs/alerts-management/migrate-alert-rules-schema-v1-to-v2alpha1/) · [仪表盘 API](https://signoz.io/docs/dashboards/dashboards-v2-api/)

## 扩展模板约定

有复杂请求体的模块末尾的请求体索引按方法和路径列出类型名。在 OpenAPI 的 components.schemas 中搜索类型名，可查嵌套字段与枚举。

所有模块复用上面的 Bash 变量。先完成[环境与认证](#环境与认证)，涉及时间的查询再执行[公共时间范围](#公共时间范围)。表格每行是一条独立命令，按需选择，不要整页运行。

- `auth` 包含 curl 选项。没有 `-X` 时，带 `--json` 的请求使用 POST，其他请求使用 GET。用 `--url-query 'limit=20'` 追加或修改查询参数，不重复传同名参数。
- `${id:?}` 表示缺少 ID 就停止。先从同一实例的列表或详情取值，每换一次资源都重新赋值。路径变量只放对应的单个路径段，特殊字符按路径段编码。查询参数由 curl 编码。
- `metric` 取指标全名，`promql` 取 PromQL 表达式。`trace_id` 和 `span_id` 分别取链路和片段的十六进制 ID。关联 ID 如 `key_id` 来自父资源详情或子列表。
- `payload` 是本次操作的完整 JSON。表中只列顶层字段，嵌套结构、枚举、时间单位、权限和模型以[对应版本 OpenAPI](https://github.com/SigNoz/signoz/blob/v0.156.0/docs/api/openapi.yml) 的路径、方法及 requestBody 为准。数组按数组提交。不要将带响应外层、只读字段或掩码的详情原样 PUT 回去。
- 只有明确需要导出文件或接收敏感结果时才设置 `output`。使用私有目录和新文件名，先执行 `umask 077`。写入后核对 HTTP 状态和响应格式，不把密钥、令牌或云凭据输出到聊天。不要把敏感请求体放进命令历史，改用 `--json @-` 从受控标准输入读取。
- 以 v0.156.0 为参考。旧接口、健康检查和日志管道可能未列入 OpenAPI，需结合目标版本和实际响应核对。部分接口依赖额外组件、版本、许可或用户身份。遇到 403 或路由不存在时，核对权限和实际部署，不自动切换身份。登录、密码重置流程、个人会话和 SSO 回调不使用服务账号模板。

### 常用参数示例

按任务选择，示例值在执行前替换。一次只准备当前操作的参数。管理操作见各模块的写入示例。

```bash
metric='container.cpu.utilization'
promql='up'
trace_id='0123456789abcdef0123456789abcdef'
span_id='0123456789abcdef'
```

按服务统计最近 30 分钟的错误 Span。相同请求体可用于查询预览，执行时只需将路径改为 `/api/v5/query_range`。一个请求可能包含多个错误 Span，统计结果不能直接当作失败请求数。

```bash
payload=$(cat <<JSON
{"start":$start_ms,"end":$end_ms,"requestType":"scalar",
 "compositeQuery":{"queries":[{"type":"builder_query","spec":{
   "name":"A","signal":"traces","filter":{"expression":"has_error = true"},
   "aggregations":[{"expression":"count()"}],"groupBy":[{"name":"service.name"}]
 }}]}}
JSON
)
curl -q "${auth[@]}" "$base/api/v5/query_range/preview" --json @- <<< "${payload:?}"
```
