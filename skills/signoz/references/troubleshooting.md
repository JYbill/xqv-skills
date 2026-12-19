# 查询排错

先在同一 Bash 会话准备[认证和时间范围](http-api.md#环境与认证)。本页使用 curl 和 jq。下列结构在 v0.156.0 上核对过，其他版本先查实际返回字段。

## 先看响应，再取数据

用下面的命令检查一个已经构造好的 v5 查询请求体 `payload`。开启 `pipefail` 后，curl 失败不会被管道末尾命令掩盖。响应可能含业务数据，仅在受控目录临时保存。

```bash
set -o pipefail
umask 077
work=$(mktemp -d)
curl -q "${auth[@]}" "$query" --json @- <<< "${payload:?}" \
  -o "$work/result.json" -w 'HTTP %{http_code} %{content_type}\n' &&
jq -e 'if .status == "success" and (.data.data.results | type == "array")
       then {warning:.data.warning, results:(.data.data.results|length)}
       else error("查询失败或响应结构不符") end' "$work/result.json"
```

只把 2xx、JSON 响应且业务成功的查询作为证据。200 返回 HTML 时检查 Web 根地址、登录重定向和路由。不要带密钥跟随跳转。检查 `data.warning.warnings[]?.message`，有结果也可能有歧义。错误响应和空结果分别处理。写操作超时先回读，不盲目重发。

| 需要的信息 | v5 响应中的位置 |
| --- | --- |
| 原始记录 | `.data.data.results[]?.rows[]?.data`，多查询先按 `queryName` 选结果 |
| 日志 | `.resources_string`、`.attributes_string`、`.attributes_number`、`.attributes_bool`。原生 ID 在 `.trace_id`、`.span_id` |
| Span | `.resource`、`.attributes`、`.name`、`.trace_id`、`.span_id`。带点的键用 `.resource["service.name"]` |
| 时间序列 | `.data.data.results[]?.aggregations[]?.series[]?`。聚合项或序列可能为空，不能将缺样本直接计作 0 |

## 字段上下文

同名字段按[字段所属对象](https://signoz.io/docs/userguide/field-context-data-types/)定位。过滤表达式用限定名，响应 JSON 仍按上表取值。

| 用途 | 写法 |
| --- | --- |
| 按操作查 Span | `span.name = 'prisma:client:db_query'` |
| 按 ID 查 Span | `span.trace_id`、`span.span_id` |
| 按 ID 查日志 | `log.trace_id`、`log.span_id` |
| 查自定义属性 | `attribute.name`、`attribute.trace_id`，仅在确实要匹配属性时使用 |
| 按操作分组 | `"groupBy":[{"name":"name","signal":"traces","fieldContext":"span","fieldDataType":"string"}]` |

不要全局替换 JSON 的 `name`，查询编号、图例和变量名各有不同用途。修正后固定同一时间窗比较结果及警告。即使新日志已删除临时属性，历史数据也可能继续触发歧义。

## 日志与链路双向核对

指定历史记录时沿用用户的起止毫秒时间戳。验证刚发出的请求时，记录触发时间，等待应用批量导出、主机采集和中心入库。下面按已知 Trace ID 分别查两个信号，最多查 6 轮，间隔 5 秒。窗口结束时间每轮刷新，仅用于近期请求。将 `trace_id` 设为实际值。

```bash
(
set -eo pipefail
[[ ${trace_id:-} =~ ^[0-9a-f]{32}$ && $trace_id != 00000000000000000000000000000000 ]] || exit 1
work=$(mktemp -d)
trap 'rm -f "$work/logs" "$work/traces"; rmdir "$work"' EXIT
for round in 1 2 3 4 5 6; do
  end_ms=$(( $(date +%s) * 1000 ))
  for signal in logs traces; do
    field=log.trace_id
    if [[ $signal == traces ]]; then field=span.trace_id; fi
    jq -nc --arg s "$signal" --arg expr "$field = '$trace_id'" --argjson t "$end_ms" \
      '{start:($t-1800000),end:$t,requestType:"raw",compositeQuery:{queries:[
        {type:"builder_query",spec:{name:"A",signal:$s,limit:200,filter:{expression:$expr}}}]}}' |
      curl -q "${auth[@]}" "$query" --json @- |
      jq -e 'if .status=="success" and (.data.warning == null) and (.data.data.results|type=="array")
        then [.data.data.results[]?.rows[]?.data | {trace_id,span_id,service:(.resource // .resources_string)["service.name"]}]
        else error("检查查询状态、字段警告或响应结构") end' > "$work/$signal"
  done
  if jq -en --slurpfile l "$work/logs" --slurpfile s "$work/traces" '
    {logs:($l[0]|length), spans:($s[0]|length),
     matched:[$l[0][] as $log | $s[0][] | select(.trace_id==$log.trace_id and
       (.span_id // "")!="" and .span_id==$log.span_id) | .span_id] | unique} |
    select(.logs>0 and .spans>0)' ; then exit 0; fi
  if [[ $round != 6 ]]; then sleep 5; fi
done
echo '等待结束，两个信号还未同时查到。核对时间、服务、采样及导出状态。' >&2
exit 1
)
```

`matched` 为空仅能核对 Trace 级关联。需要验证具体 Span 时，另用 `log.span_id` 和 `span.span_id` 精确查询。达到 200 条上限时缩小时间窗或按 Span ID 核对。Docker 日志可能使用容器名，Trace 使用应用服务名，跨信号优先按 ID 对照。堆栈是否合并看同一日志 ID 的 body 行数，不能按界面显示的行数推断。

## 有数据库 Trace，内置面板为空

先核对服务、实例、筛选时间和采样。按 [DB Call Metrics 要求](https://signoz.io/docs/apm-and-distributed-tracing/database-calls/)检查非 SERVER Span 是否带 `db.system`。分别查询 `db.system EXISTS` 与 `db.system.name EXISTS`。若后者有数据而前者没有，检查导出字段兼容性。自定义面板查到 Span 不能证明内置面板有数据。排查本身不授权修改业务代码或部署配置。
