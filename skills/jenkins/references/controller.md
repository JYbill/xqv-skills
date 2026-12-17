# 控制器、插件与维护

先读[模板约定](curl.md)，在已通过身份核对的 Bash 会话中选择单条命令。

版本头只用于辅助识别控制器。用户和插件信息按需读取，不抓取整个用户目录、私钥或凭据值。

## 身份与状态

`action_url` 可设为已核对的用户页面 URL。`/api/` 给出当前对象支持的导出格式和使用方法。

| 操作 | curl 模板 |
| --- | --- |
| 版本和响应头 | `curl -q "${file_get[@]}" "$base/login" -o /dev/null` |
| 当前身份 | `curl -q "${get[@]}" "$base/whoAmI/api/json?tree=name,authenticated,anonymous"` |
| 当前用户资料 | `curl -q "${get[@]}" "$base/me/api/json?tree=id,fullName,absoluteUrl"` |
| 指定用户资料 | `curl -q "${get[@]}" "${action_url:?}/api/json?tree=id,fullName,absoluteUrl"` |
| 控制器概览 | `curl -q "${get[@]}" "$base/api/json?tree=url,description,useSecurity,useCrumbs,quietingDown,primaryView[name,url]"` |
| 维护状态 | `curl -q "${get[@]}" "$base/api/json?tree=quietingDown,quietDownReason"` |
| API 说明 | `curl -q "${get[@]}" "$base/api/"` |
| XML 视图目录 | `curl -q "${get[@]}" "$base/api/xml?tree=views[name,url]"` |
| XPath 筛选任务 | `curl -q "${get[@]}" "$base/api/xml" --get --data-urlencode 'xpath=/*/job/name' --data-urlencode 'wrapper=names'` |

## 插件与更新中心

用 shortName 对照插件文档。enabled 表示配置为启用，active 才表示已加载。控制器版本与插件版本分别记录。

| 操作 | curl 模板 |
| --- | --- |
| 已安装插件 | `curl -q "${get[@]}" "$base/pluginManager/api/json?tree=plugins[shortName,longName,version,active,enabled]"` |
| 插件依赖 | `curl -q "${get[@]}" "$base/pluginManager/api/json?tree=plugins[shortName,dependencies[shortName,version,optional]]"` |
| 插件与核心版本 | `curl -q "${get[@]}" "$base/pluginManager/api/json?tree=plugins[shortName,version,requiredCoreVersion,bundled]"` |
| 更新站点 | `curl -q "${get[@]}" "$base/updateCenter/api/json?tree=sites[id,url]"` |
| 更新任务 | `curl -q "${get[@]}" "$base/updateCenter/api/json?tree=jobs[_class,type,status[_class]]"` |
| 是否等待重启 | `curl -q "${get[@]}" "$base/updateCenter/api/json?tree=restartRequiredForCompletion"` |
| 插件安装进度 | `curl -q "${get[@]}" "$base/updateCenter/installStatus"` |
| 检查 XML 所需插件 | `curl -q "${post[@]}" "$base/pluginManager/prevalidateConfig" "${xml[@]}"` |

## 插件变更

prevalidateConfig 只检查 XML 引用中缺少或版本过低的插件，需要管理员权限和 POST 认证。确认具体插件、版本、依赖和重启影响后，才使用安装接口。安装后用插件列表回查。检查更新会连接配置的更新站点。

| 操作 | curl 模板 |
| --- | --- |
| 刷新更新中心 | `curl -q "${post[@]}" "$base/pluginManager/checkUpdatesServer"` |
| 安装 XML 引用的缺失插件或更新旧版本 | `curl -q "${post[@]}" "$base/pluginManager/installNecessaryPlugins" "${xml[@]}"` |

## 控制器维护

以下会影响全站。先核对实例、执行器、队列、维护窗口和恢复方式。静默模式阻止新构建启动，不会自动停止现有构建。普通维护不自动重启。安全重启依赖运行环境支持，断连后先检查服务和版本。

| 操作 | curl 模板 |
| --- | --- |
| 进入静默模式 | `curl -q "${post[@]}" "$base/quietDown" --data-urlencode block=false --data-urlencode "message=${reason:?}"` |
| 退出静默模式 | `curl -q "${post[@]}" "$base/cancelQuietDown"` |
| 等待任务完成或暂停后重启 | `curl -q "${post[@]}" "$base/safeRestart" --data-urlencode "message=${reason:?}"` |
| 取消尚未执行的安全重启 | `curl -q "${post[@]}" "$base/safeRestart" --data-urlencode cancel=true` |

参考 [Jenkins 控制器](https://github.com/jenkinsci/jenkins/blob/jenkins-2.568.1/core/src/main/java/jenkins/model/Jenkins.java) 和 [PluginManager](https://github.com/jenkinsci/jenkins/blob/jenkins-2.568.1/core/src/main/java/hudson/PluginManager.java)。
