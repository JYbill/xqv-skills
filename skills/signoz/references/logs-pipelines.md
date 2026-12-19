# Logs Pipeline 管理

先完成[环境与认证](http-api.md#环境与认证)。以下命令在同一 Bash 会话分步执行，使用 jq。接口已在 SigNoz v0.156.0 验证，见该版本的[读取](https://github.com/SigNoz/signoz/blob/v0.156.0/frontend/src/api/pipeline/get.ts)、[预览](https://github.com/SigNoz/signoz/blob/v0.156.0/frontend/src/api/pipeline/preview.ts)和[写入](https://github.com/SigNoz/signoz/blob/v0.156.0/frontend/src/api/pipeline/post.ts)实现。其他版本先核对路由。只有明确授权修改目标实例时才执行发布或回退。

## 读取与备份

读取路径要带 `/latest`。省略该段可能返回前端 HTML。保存完整响应和可回退的规则列表，以下命令任一步失败都先停止。私有备份保留到验收完成，不提交到仓库。

```bash
set -o pipefail
umask 077
work=$(mktemp -d)
pipes="$base/api/v1/logs/pipelines"
curl -q "${auth[@]}" "$pipes/latest" -o "$work/before.json" -w 'HTTP %{http_code} %{content_type}\n' &&
jq -e 'select(.status=="success" and (.data.pipelines|type=="array")) |
  .data | {version,deployStatus,rules:[.pipelines[]|{name,enabled,orderId}]}' "$work/before.json" &&
jq '{pipelines:.data.pipelines}' "$work/before.json" > "$work/rollback.json"
```

新实例可能是空数组且没有版本号。模板文件与预览样本分开保存。检查是否已有同功能规则，前一版仍在部署时先回读。**POST 提交整份规则列表，遗漏的其他规则会从新版本消失。** 不要单独提交一个处理器或把 GET 响应包直接回写。

## 合并与预览

`template` 指向只含一条目标规则的 JSON 文件，顶层为 `{"pipelines":[...]}`。从源实例导出时只复制 `name`、`alias`、`description`、`enabled`、`orderId`、`filter`、`config`。不要复制来源实例的用户信息及管道 ID。处理器的 `id`、`output` 是内部引用，必须保留。确认同名规则允许更新后按原位置替换，新增规则追加到末尾。多条同名时停止。

```bash
jq -e --slurpfile tpl "${template:?}" '
  .pipelines as $old | $tpl[0].pipelines as $items | $items[0] as $new |
  if ($items|length)!=1 or ($new.name // "")=="" or ($new.config|length)==0
    then error("模板需要一条完整的命名规则") else . end |
  [$old[]|select(.name==$new.name)] as $hits |
  if ($hits|length)>1 then error("同名规则不唯一")
  elif ($hits|length)==1 then {pipelines:[$old[]|if .name==$new.name then ($new + {orderId:.orderId}) else . end]}
  else {pipelines:($old+[$new+{orderId:(($old|length)+1)}])} end
' "$work/rollback.json" > "$work/candidate.json"
```

关联文本日志时，仅匹配正文包含 `[traceId=` 的记录。用 Regex 捕获 `\[traceId=(?P<app_tmp_trace_id>[0-9a-fA-F]{32})\](?:[ \t]+\[spanId=(?P<app_tmp_span_id>[0-9a-fA-F]{16})\])?`。Trace Parser 从临时属性写入原生字段，再以两个 Remove 删除临时属性。避免覆盖原有同名业务字段。不要为只有 Trace ID 的日志生成 Span ID。多行合并在采集端按容器及输出流处理，中心管道不能修复已经拆开的历史记录。

下例用合成日志测试上述关联规则。按实际过滤条件补充资源标签。预览不发布，检查原始 ID、无匹配记录、临时属性清理及其他规则是否仍然生效。

```bash
jq --argjson t "$(date +%s)" '
  .logs=(["[traceId=123456789012345678901234567890ab] [spanId=0123456789abcdef] ok",
    "[traceId=123456789012345678901234567890ab] only","no id","[traceId=invalid]"] |
    to_entries | map({id:(.key|tostring),timestamp:($t*1000000000),body:.value,
      resources_string:{"service.name":"sample"},attributes_string:{keep:"ok"}}))
' "$work/candidate.json" |
curl -q "${auth[@]}" "$pipes/preview" --json @- |
jq -e 'select(.status=="success" and (.data.logs|length)==4) | .data.logs[] |
 {id,trace_id,span_id,keep:.attributes_string.keep,keys:((.attributes_string // {})|keys)}'
```

## 发布与回读

核对候选文件与备份的差异。若远端版本或内容已变，重新读取并合并，不能覆盖并行变更。以下发布命令不带预览样本。并发检查不能替代服务端事务。

```bash
curl -q "${auth[@]}" "$pipes/latest" -o "$work/check.json" &&
jq -e --slurpfile old "$work/before.json" '
  .status=="success" and .data.version==$old[0].data.version and
  .data.pipelines==$old[0].data.pipelines and .data.deployStatus!="in_progress"
' "$work/check.json" &&
curl -q "${auth[@]}" "$pipes" --json "@$work/candidate.json" -o "$work/posted.json" &&
jq -e 'select(.status=="success")|.data|{version,deployStatus}' "$work/posted.json"
```

返回 `in_progress` 时隔几秒再次读取，最多等待约一分钟。比较版本、规则顺序、过滤条件及处理器配置，允许服务端补齐默认字段。只有目标版本返回 `deployed` 且新日志验收通过，才能报告完成。超时或断连时先回读，不能直接重发。

```bash
curl -q "${auth[@]}" "$pipes/latest" -o "$work/live.json" &&
jq -e 'select(.status=="success")|.data|{version,deployStatus,
  rules:[.pipelines[]|{name,enabled,processors:[.config[].type]}]}' "$work/live.json"
```

用新请求做[日志与链路双向核对](troubleshooting.md#日志与链路双向核对)。确认只有目标服务受影响，日志条数、堆栈及原生 ID 符合预期。

## 回退

先核实当前版本仍是本次发布的版本。若已有后续修改，基于最新列表只撤回本次改动，保留其他规则。无后续变更且确认要完整回退时，以下命令仅准备候选文件。空数组会清空列表，必须核实原列表确实为空。

```bash
jq -e --slurpfile posted "$work/posted.json" '
  .status=="success" and .data.version!=null and .data.version==$posted[0].data.version
' "$work/live.json" &&
cp "$work/live.json" "$work/before-rollback.json" &&
cp "$work/rollback.json" "$work/restore.json"
```

重新预览。发布时将并发检查的基准改为 `before-rollback.json`，请求体改为 `restore.json`，响应另存。回读新版本并验证新日志，保留首次备份。
