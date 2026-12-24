# 触发、队列与 Pipeline

先读[模板约定](curl.md)，在已通过身份核对的 Bash 会话中选择单条命令。

触发构建前先读[触发规则](remote-access-api.md#触发任务)。默认只触发一次并报告状态和队列地址。查询队列、等待完成、跟随日志和部署验收需要对应的任务范围。

## 校验声明式流水线

确认控制器支持 Pipeline Model Definition 插件的校验接口。将待校验的 UTF-8 脚本写入受限临时文件，用 `jenkinsfile` 指定文件路径，沿用[公共参数](curl.md)中的认证和 POST 配置。此请求不保存任务，也不触发构建。

```bash
curl -q "${post[@]}" -F "jenkinsfile=<${jenkinsfile:?}" "$base/pipeline-model-converter/validate"
```

检查 HTTP 状态和 `$body`。HTTP 200 也可能包含语法错误，成功响应示例为 `Jenkinsfile successfully validated.`。失败时只摘录脱敏后的行号和原因。接口不可用时标记未校验，不以触发构建代替校验。语法通过不能证明节点、凭据或构建命令可用。

## 触发

先查询参数定义。`param` 是参数名，`value` 是普通值；多个参数重复传 `--data-urlencode`。敏感参数用无末尾换行的私有文件。文件参数按插件和实际表单使用，不与普通参数混淆。`delay` 是静默期。

| 操作 | curl 模板 |
| --- | --- |
| 无参数构建 | `curl -q "${post[@]}" "${job_url%/}/build"` |
| 指定静默期 | `curl -q "${post[@]}" "${job_url%/}/build?delay=30sec"` |
| 普通参数 | `curl -q "${post[@]}" "${job_url%/}/buildWithParameters" --data-urlencode "${param:?}=${value?}"` |
| 敏感参数 | `curl -q "${post[@]}" "${job_url%/}/buildWithParameters" --data-urlencode "${param:?}@${value_file:?}"` |
| 上传文件参数 | `curl -q "${post[@]}" "${job_url%/}/buildWithParameters" --form "${param:?}=@${upload_file:?}"` |

## 队列与取消

使用触发响应的 Location 定位队列项。`queue_id` 只填已核实的数字。`queue_url` 指向具体队列项。只有排队中的项才能取消。若已产生 executable，取消队列的授权不包含停止构建。

| 操作 | curl 模板 |
| --- | --- |
| 当前队列 | `curl -q "${get[@]}" "$base/queue/api/json?tree=items[id,url,task[name,url],why,inQueueSince]"` |
| 阻塞与等待 | `curl -q "${get[@]}" "$base/queue/api/json?tree=items[id,blocked,buildable,stuck,why,task[name,url]]"` |
| 按数字 ID 查队列项 | `curl -q "${get[@]}" "$base/queue/item/${queue_id:?}/api/json?tree=id,task[name,url],cancelled,why,executable[number,url]"` |
| 按 Location 跟踪 | `curl -q "${get[@]}" "${queue_url%/}/api/json?tree=id,cancelled,why,blocked,buildable,executable[number,url]"` |
| 查询任务是否入队 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=inQueue,queueItem[id,url,why,inQueueSince]"` |
| 固定构建查终态 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=number,queueId,url,building,result"` |
| 取消单个排队项 | `curl -q "${post[@]}" "$base/queue/cancelItem" --data-urlencode "id=${queue_id:?}"` |

## 流水线阶段

以下依赖 Pipeline REST API 插件。`node_id` 取阶段或步骤返回的 ID，与构建机名称无关。优先使用响应中的链接。审批 URL 必须属于当前控制器及本次构建。

| 操作 | curl 模板 |
| --- | --- |
| 流水线描述 | `curl -q "${get[@]}" "${job_url%/}/wfapi/describe"` |
| 流水线运行历史 | `curl -q "${get[@]}" "${job_url%/}/wfapi/runs"` |
| 当前构建各阶段 | `curl -q "${get[@]}" "${build_url%/}/wfapi/describe"` |
| 阶段或步骤详情 | `curl -q "${get[@]}" "${build_url%/}/execution/node/${node_id:?}/wfapi/describe"` |
| 节点日志 | `curl -q "${get[@]}" "${build_url%/}/execution/node/${node_id:?}/wfapi/log"` |
| 待人工输入 | `curl -q "${get[@]}" "${build_url%/}/wfapi/pendingInputActions"` |
| 流水线制品 | `curl -q "${get[@]}" "${build_url%/}/wfapi/artifacts"` |

## 人工审批与重跑

审批会改变执行结果，必须明确授权对应的输入项和动作。`action_url` 每次取本次响应的 proceedUrl 或 abortUrl。仅无输入项时可直接同意。需要参数时先核对表单，不能用空审批绕过。阶段重启和 Replay 按[重跑规则](remote-access-api.md#重跑阶段重启与-replay)核对插件及表单。阶段重启和 Replay 使用 Jenkins 的结构化表单，参数名为 `json`。在私有临时目录准备 UTF-8 JSON，按插件实际表单保留必要字段。普通重跑不使用这些入口。

- `restart_form` 指向含 `{"stageName":"Test"}` 的文件，阶段名以本次构建返回的顶层列表为准。
- `replay_form` 指向含 `mainScript` 的 JSON 文件。脚本必须是正确转义的 JSON 字符串。只有经授权修改共享脚本时才按实际表单增加对应字段。
- `replay/rebuild` 仅在插件明确提供该动作时按原脚本重建。不要将它与修改脚本的 Replay 混用。

| 操作 | curl 模板 |
| --- | --- |
| 同意无参数输入或驳回（按目标 URL 选择其一） | `curl -q "${post[@]}" "${action_url:?}"` |
| 检查重启能力与可选阶段 | `curl -q "${get[@]}" "${build_url%/}/restart/api/json?tree=restartEnabled,restartableStages"` |
| 查看可重启阶段页面 | `curl -q "${get[@]}" "${build_url%/}/restart/"` |
| 从指定阶段重启 | `curl -q "${post[@]}" "${build_url%/}/restart/restart" --data-urlencode "json@${restart_form:?}"` |
| 核对 Replay 表单 | `curl -q "${file_get[@]}" "${build_url%/}/replay/" -o "$jenkins_tmp_dir/replay.html"` |
| 按原流水线脚本重建 | `curl -q "${post[@]}" "${build_url%/}/replay/rebuild"` |
| 提交已审核的 Replay 脚本 | `curl -q "${post[@]}" "${build_url%/}/replay/run" --data-urlencode "json@${replay_form:?}"` |

## 停止

先查询具体构建状态。按[停止规则](remote-access-api.md#停止构建)选择单个动作，禁止自动逐级执行。`term` 和 `kill` 仅限支持这些操作的 Pipeline，且各自需要额外授权。

| 操作 | curl 模板 |
| --- | --- |
| 普通停止 | `curl -q "${post[@]}" "${build_url%/}/stop"` |
| 强制终止 | `curl -q "${post[@]}" "${build_url%/}/term"` |
| 最后手段 | `curl -q "${post[@]}" "${build_url%/}/kill"` |

参考 [Remote Access API](https://www.jenkins.io/doc/book/using/remote-access-api/)、[Pipeline REST API](https://plugins.jenkins.io/pipeline-rest-api/)、[阶段重启实现](https://github.com/jenkinsci/pipeline-model-definition-plugin/blob/master/pipeline-model-definition/src/main/java/org/jenkinsci/plugins/pipeline/modeldefinition/actions/RestartDeclarativePipelineAction.java)、[Replay 实现](https://github.com/jenkinsci/workflow-cps-plugin/blob/master/plugin/src/main/java/org/jenkinsci/plugins/workflow/cps/replay/ReplayAction.java) 和 [停止构建](https://www.jenkins.io/doc/book/using/aborting-a-build/)。
