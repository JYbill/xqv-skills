# 构建节点、标签与执行器

先读[模板约定](curl.md)，在已通过身份核对的 Bash 会话中选择单条命令。

以 `computer` API 的实际构建机为准。`agent_url` 取目标构建机页面的 URL，`label_url` 取标签页面的 URL。标签名可能是表达式。控制器内置节点不套用普通代理的配置、断开或删除操作。

## 容量与排队

节点临时离线、连接中断和执行器忙碌是不同状态。把任务标签、队列 why、节点状态和实际执行器一起查。

| 操作 | curl 模板 |
| --- | --- |
| 总执行器与忙碌数 | `curl -q "${get[@]}" "$base/computer/api/json?tree=totalExecutors,busyExecutors"` |
| 节点列表 | `curl -q "${get[@]}" "$base/computer/api/json?tree=computer[displayName,offline,temporarilyOffline,idle,numExecutors]"` |
| 节点与标签对应关系 | `curl -q "${get[@]}" "$base/computer/api/json?tree=computer[displayName,assignedLabels[name]]"` |
| 运行中的构建 | `curl -q "${get[@]}" "$base/computer/api/json?tree=computer[displayName,executors[number,idle,progress,currentExecutable[number,url]]]"` |
| 独立执行器 | `curl -q "${get[@]}" "$base/computer/api/json?tree=computer[displayName,oneOffExecutors[number,currentExecutable[number,url]]]"` |
| 节点离线原因 | `curl -q "${get[@]}" "${agent_url%/}/api/json?tree=displayName,offline,temporarilyOffline,offlineCauseReason"` |
| 节点启动能力 | `curl -q "${get[@]}" "${agent_url%/}/api/json?tree=displayName,launchSupported,manualLaunchAllowed,offline"` |
| 节点说明与容量 | `curl -q "${get[@]}" "${agent_url%/}/api/json?tree=displayName,description,numExecutors,idle,assignedLabels[name]"` |
| 节点监控数据 | `curl -q "${get[@]}" "${agent_url%/}/api/json?tree=monitorData[*]"` |
| 节点连接日志 | `curl -q "${file_get[@]}" "${agent_url%/}/logText/progressiveText?start=${offset:-0}" -o "$jenkins_tmp_dir/agent.log"` |
| 节点 XML | `curl -q "${file_get[@]}" "${agent_url%/}/config.xml" -o "$jenkins_tmp_dir/node-original.xml"` |
| 标签容量 | `curl -q "${get[@]}" "${label_url%/}/api/json?tree=name,offline,totalExecutors,busyExecutors,idleExecutors"` |
| 标签下的节点 | `curl -q "${get[@]}" "${label_url%/}/api/json?tree=name,nodes[nodeName,displayName]"` |
| 绑定标签的传统任务 | `curl -q "${get[@]}" "${label_url%/}/api/json?tree=name,tiedJobs[name,url]"` |

## 节点维护

临时离线仅用于停止分配新任务。`toggleOffline` 会反转当前状态，执行前后核对 temporarilyOffline。断开连接会影响正在执行的构建。启动前先查节点类型、连接状态和启动权限。

| 操作 | curl 模板 |
| --- | --- |
| 切换临时离线状态 | `curl -q "${post[@]}" "${agent_url%/}/toggleOffline" --data-urlencode "offlineMessage=${reason:?}"` |
| 更新离线原因 | `curl -q "${post[@]}" "${agent_url%/}/changeOfflineCause" --data-urlencode "offlineMessage=${reason:?}"` |
| 启动代理连接 | `curl -q "${post[@]}" "${agent_url%/}/launchSlaveAgent"` |
| 断开代理连接 | `curl -q "${post[@]}" "${agent_url%/}/doDisconnect" --data-urlencode "offlineMessage=${reason:?}"` |
| 更新节点说明 | `curl -q "${post[@]}" "${agent_url%/}/submitDescription" --data-urlencode "description@${description_file:?}"` |
| 刷新节点监控 | `curl -q "${post[@]}" "$base/computer/updateNow"` |

## 节点配置

只使用已审核的节点 XML。检查节点名、工作目录、标签、凭据引用和启动器。复制后可能还要在界面完成配置。删除前确认节点唯一、没有运行中的任务，且不由云插件自动管理。

| 操作 | curl 模板 |
| --- | --- |
| 创建节点 | `curl -q "${post[@]}" "$base/computer/createItem" --url-query "name=${new_name:?}" "${xml[@]}"` |
| 复制节点 | `curl -q "${post[@]}" "$base/computer/createItem" --data-urlencode mode=copy --data-urlencode "from=${source_name:?}" --data-urlencode "name=${new_name:?}"` |
| 保存节点 XML | `curl -q "${post[@]}" "${agent_url%/}/config.xml" "${xml[@]}"` |
| 删除节点 | `curl -q "${post[@]}" "${agent_url%/}/doDelete"` |

核心实现见 [ComputerSet](https://github.com/jenkinsci/jenkins/blob/jenkins-2.568.1/core/src/main/java/hudson/model/ComputerSet.java)、[Computer](https://github.com/jenkinsci/jenkins/blob/jenkins-2.568.1/core/src/main/java/hudson/model/Computer.java) 和 [SlaveComputer](https://github.com/jenkinsci/jenkins/blob/jenkins-2.568.1/core/src/main/java/hudson/slaves/SlaveComputer.java)。
