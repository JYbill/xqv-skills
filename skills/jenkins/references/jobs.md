# 任务、目录与视图

先读[模板约定](curl.md)，在已通过身份核对的 Bash 会话中选择单条命令。

已有任务 URL 时先用下方「任务身份」核对全名、地址和类型。缺少准确地址时，从控制器、视图或已确认的 Folder 逐层查找。多分支任务的父项负责索引，具体分支才是构建目标。

## 发现与参数

字段随任务类型和插件变化。先查 `_class`，避免把字段缺失解读成空值。参数默认值可能含凭据，先取名称和类型。

| 操作 | curl 模板 |
| --- | --- |
| 根目录 | `curl -q "${get[@]}" "$base/api/json?tree=jobs[name,url,_class]"` |
| 根目录分页 | `curl -q "${get[@]}" "$base/api/json?tree=jobs[name,url,_class]{0,50}"` |
| Folder 子任务 | `curl -q "${get[@]}" "${folder_url%/}/api/json?tree=fullName,jobs[name,fullName,url,_class,color]"` |
| 分支与最近结果 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=jobs[name,url,color,buildable,lastBuild[number,result,building]]{0,50}"` |
| 任务身份 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=name,fullName,displayName,fullDisplayName,url,_class"` |
| 可构建性 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=buildable,disabled,inQueue,queueItem[id,url,why],nextBuildNumber"` |
| 并发与标签 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=concurrentBuild,assignedLabelString"` |
| 健康评分 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=color,healthReport[score,description]"` |
| 参数名和类型 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=property[parameterDefinitions[name,type,_class]]"` |
| 参数选项 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=property[parameterDefinitions[name,choices,description]]"` |
| 上游与下游 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=upstreamProjects[name,url],downstreamProjects[name,url]"` |
| SCM 类型 | `curl -q "${get[@]}" "${job_url%/}/api/json?tree=scm[_class]"` |
| 任务说明 | `curl -q "${get[@]}" "${job_url%/}/description"` |
| 任务配置原件 | `curl -q "${file_get[@]}" "${job_url%/}/config.xml" -o "$jenkins_tmp_dir/job-original.xml"` |
| 远端配置复查 | `curl -q "${file_get[@]}" "${job_url%/}/config.xml" -o "$jenkins_tmp_dir/job-current.xml"` |
| 实例提供的接口说明 | `curl -q "${get[@]}" "${job_url%/}/api/"` |

## 创建和修改任务

对照已有 Pipeline 时，分开保存参考任务和目标任务的 `config.xml`。核对任务属性里的参数、构建保留策略和触发器，以及脚本里的 `parameters`、`options` 和 `triggers`。只修改脚本时保留目标任务的其他配置。

- 内联脚本位于 `definition/script`。用 XML 解析器读写该字段，将提取的脚本原文用于[声明式语法校验](pipeline.md#校验声明式流水线)。从 SCM 加载的任务按 `definition/scm` 和 `scriptPath` 找到对应版本的 Jenkinsfile。
- 创建和更新都使用[提交 XML](curl.md#提交-xml)中的 `xml` 数组，设置好 `xml_file` 后再定义数组，避免发出旧文件或漏传 UTF-8 字符集。保存前复查目标，保存后比较解析出的脚本、中文说明和参数，核实启用状态及触发器。
- 保存返回 500、超时或断线时，先回读目标。新建任务先查父目录。已生效就不再提交，状态不明时不要改用其他入口重发。若仅中文乱码，先核对文件编码和请求头，再从未损坏的原文生成修正差异。

`parent_url` 取控制器或目标目录 URL。`new_name` 是新名称，`source_name` 是 Jenkins 能从目标目录解析的源任务名。复制可能带入自动触发器。仅提交经过审阅的 XML，先按[配置修改](remote-access-api.md#配置修改)复查并发变化。`--url-query` 需要 curl 7.87 或更高版本。

| 操作 | curl 模板 |
| --- | --- |
| 从 XML 创建任务或 Folder | `curl -q "${post[@]}" "${parent_url%/}/createItem" --url-query "name=${new_name:?}" "${xml[@]}"` |
| 复制任务 | `curl -q "${post[@]}" "${parent_url%/}/createItem" --data-urlencode "name=${new_name:?}" --data-urlencode mode=copy --data-urlencode "from=${source_name:?}"` |
| 重命名 | `curl -q "${post[@]}" "${job_url%/}/confirmRename" --data-urlencode "newName=${new_name:?}"` |
| 更新任务说明 | `curl -q "${post[@]}" "${job_url%/}/submitDescription" --data-urlencode "description@${description_file:?}"` |
| 保存任务配置 | `curl -q "${post[@]}" "${job_url%/}/config.xml" "${xml[@]}"` |
| 禁用任务 | `curl -q "${post[@]}" "${job_url%/}/disable"` |
| 启用任务 | `curl -q "${post[@]}" "${job_url%/}/enable"` |
| 立即检查 SCM 变更 | `curl -q "${post[@]}" "${job_url%/}/polling"` |
| 扫描多分支父项 | `curl -q "${post[@]}" "${job_url%/}/build"` |

## 视图

ListView 支持显式添加和移除任务。正则或过滤器可能让已移除的任务继续显示。`item_name` 是相对于视图所属目录的任务名。

| 操作 | curl 模板 |
| --- | --- |
| 视图与默认视图 | `curl -q "${get[@]}" "$base/api/json?tree=primaryView[name,url],views[name,url,_class]"` |
| 视图任务 | `curl -q "${get[@]}" "${view_url%/}/api/json?tree=name,url,jobs[name,url,color,_class]"` |
| 视图下的最近构建 | `curl -q "${get[@]}" "${view_url%/}/api/json?tree=jobs[name,lastBuild[number,building,result,url]]{0,50}"` |
| 读取视图 XML | `curl -q "${file_get[@]}" "${view_url%/}/config.xml" -o "$jenkins_tmp_dir/view-original.xml"` |
| 创建视图 | `curl -q "${post[@]}" "${parent_url%/}/createView" --url-query "name=${new_name:?}" "${xml[@]}"` |
| 更新视图 | `curl -q "${post[@]}" "${view_url%/}/config.xml" "${xml[@]}"` |
| 更新视图说明 | `curl -q "${post[@]}" "${view_url%/}/submitDescription" --data-urlencode "description@${description_file:?}"` |
| 加入已有任务 | `curl -q "${post[@]}" "${view_url%/}/addJobToView" --data-urlencode "name=${item_name:?}"` |
| 移出任务 | `curl -q "${post[@]}" "${view_url%/}/removeJobFromView" --data-urlencode "name=${item_name:?}"` |

## 删除

只在已明确授权删除该资源且已核对完整路径和影响时使用。删除任务会丢失构建记录和制品。Folder 删除会影响其子任务，需单独核实全部范围。删除视图后回读所属目录的视图列表。

| 操作 | curl 模板 |
| --- | --- |
| 删除视图 | `curl -q "${post[@]}" "${view_url%/}/doDelete"` |
| 删除任务 | `curl -q "${post[@]}" "${job_url%/}/doDelete"` |

核心实现见 [ItemGroupMixIn](https://github.com/jenkinsci/jenkins/blob/jenkins-2.568.1/core/src/main/java/hudson/model/ItemGroupMixIn.java)、[ListView](https://github.com/jenkinsci/jenkins/blob/jenkins-2.568.1/core/src/main/java/hudson/model/ListView.java) 和 [ParameterizedJobMixIn](https://github.com/jenkinsci/jenkins/blob/jenkins-2.568.1/core/src/main/java/jenkins/model/ParameterizedJobMixIn.java)。
