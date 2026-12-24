# 构建、版本、日志与制品

先读[模板约定](curl.md)，在已通过身份核对的 Bash 会话中选择单条命令。

按[构建查询规则](remote-access-api.md#构建revision日志与制品)核对版本。以下所有详情请求使用固定构建号，不能把 `lastBuild` 当作刚触发的构建。

## 构建历史

`builds` 通常仅含最近 100 次。`allBuilds` 可能开销较大，指定窄范围，`{20,40}` 表示从索引 20 开始，不含 40。构建号可能不连续。

| 操作 | curl 模板 |
| --- | --- |
| 最近 20 次构建 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=builds[number,url,result,building,timestamp,duration]{0,20}"` |
| 更早的构建 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=allBuilds[number,url,timestamp,result]{100,120}"` |
| 首次和最近构建 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=firstBuild[number,url],lastBuild[number,url,building,result]"` |
| 最近完成的构建 | `curl -q "${get[@]}" "${job_url%/}/lastCompletedBuild/api/json?tree=number,url,result,duration"` |
| 最近成功的构建 | `curl -q "${get[@]}" "${job_url%/}/lastSuccessfulBuild/api/json?tree=number,url,result"` |
| 最近稳定构建 | `curl -q "${get[@]}" "${job_url%/}/lastStableBuild/api/json?tree=number,url,result"` |
| 最近失败构建 | `curl -q "${get[@]}" "${job_url%/}/lastFailedBuild/api/json?tree=number,url,result"` |
| 最近不稳定构建 | `curl -q "${get[@]}" "${job_url%/}/lastUnstableBuild/api/json?tree=number,url,result"` |
| 最近未成功构建 | `curl -q "${get[@]}" "${job_url%/}/lastUnsuccessfulBuild/api/json?tree=number,url,result"` |
| 按队列 ID 查候选 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=builds[queueId,number,url,building,result]{0,50}"` |

## 构建详情与 Git

用户要指定分支的最新镜像时，先用目标仓库的 `git ls-remote --heads origin "refs/heads/$branch"` 核对远端 SHA。按分支和平台筛选近期构建，再核对实际检出的 Revision。已有匹配的成功构建且有推送证据时，可直接返回镜像地址，无需重复构建。

- 需要触发且已获授权时，显式传入任务支持的分支和平台参数。用户要求跟进到完成时，用队列 ID 锁定构建号。交付前复查远端 SHA，若分支已前进，说明该镜像对应的版本，不擅自追加构建。
- 对每个目标仓库分别核对推送日志中的完整标签、摘要和构建终态。构建层显示 `DONE` 只说明该步骤完成。若日志停在此处或出现 durable-task 心跳错误，先查实际执行节点的[离线原因和磁盘监测](agents.md)，再判断是否需要重跑。镜像已推送、仓库独立核验和目标站点已部署分别报告。

`timestamp` 和 `duration` 以毫秒计。构建未结束时 `result` 可能为 null。Git、变更集和测试字段依赖插件。只在需要时取提交说明或参数，保留在临时目录内脱敏。

| 操作 | curl 模板 |
| --- | --- |
| 构建状态 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=number,url,building,inProgress,result,queueId"` |
| 耗时及预估 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=number,timestamp,duration,estimatedDuration"` |
| 保留状态 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=number,keepLog"` |
| 构建号文本 | `curl -q "${get[@]}" "${build_url%/}/buildNumber"` |
| 构建时间文本 | `curl -q "${get[@]}" "${build_url%/}/buildTimestamp" --get --data-urlencode 'format=yyyy-MM-dd HH:mm:ss Z'` |
| 执行节点（传统任务） | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=builtOn,number"` |
| 已挂载的 action | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=actions[_class]"` |
| 触发来源 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=actions[causes[_class,shortDescription,userId,upstreamProject,upstreamBuild,upstreamUrl]]"` |
| 参数名称 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=actions[parameters[name,_class]]"` |
| 构建参数原值 | `curl -q "${file_get[@]}" "${build_url%/}/api/json?tree=actions[parameters[name,value]]" -o "$jenkins_tmp_dir/parameters.json"` |
| Git 检出 SHA | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=actions[_class,lastBuiltRevision[SHA1,branch[name,SHA1]]]"` |
| 传统任务变更集 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=changeSet[kind,items[commitId,timestamp,author[fullName],msg]]"` |
| 流水线变更集 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=changeSets[kind,items[commitId,timestamp,author[fullName],msg]]"` |
| 流水线变更文件 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=changeSets[items[commitId,affectedPaths]]"` |
| 传统任务关联人员 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=culprits[fullName]"` |
| 构建详情 XML | `curl -q "${get[@]}" "${build_url%/}/api/xml?tree=number,result,building,timestamp,duration"` |

## 日志与制品

增量日志从 `offset=0` 开始。每次从响应头读取 `X-Text-Size`，只有 `X-More-Data: true` 且用户要求跟随时再取下一段。下载用已校验并逐段编码的 `artifact_path`，拒绝绝对路径和 `..`。外部存储返回跳转时不要向其他域转发 Jenkins 认证。指纹是 Jenkins 记录的 MD5 关联，不能替代可信的完整性校验。

| 操作 | curl 模板 |
| --- | --- |
| 增量纯文本 | `curl -q "${file_get[@]}" "${build_url%/}/logText/progressiveText?start=${offset:-0}" -o "$jenkins_tmp_dir/log.part"` |
| 完整控制台 | `curl -q "${file_get[@]}" "${build_url%/}/consoleText" -o "$jenkins_tmp_dir/console.txt"` |
| 列出制品 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=artifacts[fileName,relativePath,displayPath]"` |
| 下载单个制品 | `curl -q "${file_get[@]}" "${build_url%/}/artifact/${artifact_path:?}" --max-time 600 -o "$jenkins_tmp_dir/artifact.bin"` |
| 构建指纹 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=fingerprint[fileName,hash,original[name,number]]"` |
| 按指纹找来源和用途 | `curl -q "${get[@]}" "$base/fingerprint/${md5:?}/api/json?tree=fileName,hash,original[name,number],usage[name,ranges[start,end]]"` |
| 时间戳日志（Timestamper） | `curl -q "${get[@]}" "${build_url%/}/timestamps/" --get --data-urlencode 'time=HH:mm:ss.SSS' --data-urlencode 'startLine=-100' --data-urlencode appendLog` |

## 测试报告

仅在存在 JUnit 报告时使用。从报告页获取实际测试对象 URL 填入 `action_url`。失败堆栈和测试输出可能包含敏感数据。

| 操作 | curl 模板 |
| --- | --- |
| 构建测试统计 | `curl -q "${get[@]}" "${build_url%/}/api/json?tree=actions[_class,totalCount,failCount,skipCount]"` |
| JUnit 汇总 | `curl -q "${get[@]}" "${build_url%/}/testReport/api/json?tree=duration,passCount,failCount,skipCount"` |
| 测试套件 | `curl -q "${get[@]}" "${build_url%/}/testReport/api/json?tree=suites[name,duration,cases[name,className,status,duration]]{0,10}"` |
| 单条用例 | `curl -q "${get[@]}" "${action_url:?}/api/json?tree=name,className,status,duration,errorDetails"` |

## 更新记录与删除

保留开关会反转现状，先检查 `keepLog`。仅对已结束且明确授权删除的构建使用删除请求，遵循[删除构建](remote-access-api.md#删除构建)并回读核对。

| 操作 | curl 模板 |
| --- | --- |
| 更新构建说明 | `curl -q "${post[@]}" "${build_url%/}/submitDescription" --data-urlencode "description@${description_file:?}"` |
| 切换构建保留 | `curl -q "${post[@]}" "${build_url%/}/toggleLogKeep"` |
| 删除单次构建 | `curl -q "${post[@]}" "${build_url%/}/doDelete"` |

参考 [Run](https://github.com/jenkinsci/jenkins/blob/jenkins-2.568.1/core/src/main/java/hudson/model/Run.java)、[Job](https://github.com/jenkinsci/jenkins/blob/jenkins-2.568.1/core/src/main/java/hudson/model/Job.java)、[JUnit](https://plugins.jenkins.io/junit/) 和 [Timestamper](https://plugins.jenkins.io/timestamper/)。
