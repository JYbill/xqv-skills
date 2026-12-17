# Jenkins curl 模板约定

模板参照 Jenkins 2.568.1 核心源码。随插件提供的接口以实例版本为准。

先按[环境与凭据选择](remote-access-api.md#环境与凭据选择)选择同一实例的地址和身份，执行[临时认证与 cookie](remote-access-api.md#临时认证与-cookie)中的身份核验。使用密码时，在首次写入或其他 POST 前完成 crumb 和 cookie 准备，再生成下列参数。无需单独的 CLI、脚本或持久化认证文件。

## 公共参数

在同一 Bash 会话执行。下列数组只包含参数和临时文件路径。每条命令输出 HTTP 状态和内容类型。最近一次的响应头、正文保存在临时目录中，下一次请求会覆盖同名文件，先提取需要保留的证据。

```bash
base=${JENKINS_URL%/}
headers="$jenkins_tmp_dir/response.headers"
body="$jenkins_tmp_dir/response.body"
get=("${jenkins_curl_args[@]}" -D "$headers" -o "$body" -w '%{http_code} %{content_type}\n')
post=("${get[@]}" --request POST)
file_get=("${jenkins_curl_args[@]}" -D "$headers" -w '%{http_code} %{content_type}\n')
```

- 只选匹配任务的单条请求，表格中的命令互为备选。所有 `curl -q` 都跳过默认 curl 配置。未开启自动重试和重定向。
- curl 退出码只说明传输情况。检查状态、内容类型和响应正文。3xx 先确认 Location，200 HTML 不能当作 JSON，403 按[诊断表](remote-access-api.md#只读检查与故障诊断)排查。JSON、XML、日志和响应头可能包含密钥或 cookie，禁止整份打印。
- 指定其他输出文件的模板单独使用 `file_get`，避免同一个 URL 对应两个输出选项。下载先检查返回码和文件格式，再按授权交付。普通 API 结果可按需用 `jq` 或现有 JSON 工具提取字段。

## 选择目标

根据已授权的控制器和上一步返回结果逐项赋值。来源为用户链接、队列 Location、插件链接或表单时，都要核对协议、主机、端口和上下文路径。相对链接先按原响应 URL 解析。不要将认证参数用于另一个控制器、外部下载站或用户任意给出的回调地址。

| 变量 | 来源 |
| --- | --- |
| `parent_url`、`folder_url` | 创建资源时的父目录和已存在的 Folder。根目录使用 `$base` |
| `job_url`、`view_url` | Jenkins API 返回的任务或视图 URL，保留分支名已有的百分号编码 |
| `queue_url`、`queue_id` | 触发响应的队列 URL、对应的数字 ID |
| `build_url` | 队列项的 executable.url 或任务历史中带具体构建号的 URL |
| `agent_url`、`label_url` | 节点和标签详情页 URL |
| `action_url` | 当前操作对应的资源或表单 URL。每次切换操作都重新确认 |
| `description_file` | 只含目标说明正文的 UTF-8 文件。空文件会清空说明 |
| `reason` | 已确认的维护或离线原因 |

替换任务或构建后重新取关联变量。路径片段和 ID 必须属于当前目标。模板中的 `${变量:?}` 会在变量缺失或为空时停止。目录查询不要使用无界的 depth。分页中的花括号和字段筛选中的方括号依赖认证参数中的 `--globoff`。

## 提交 XML

只在任务明确要求时准备。将 `xml_file` 指向已审阅的本地 UTF-8 XML 文件。变更前保留原件、对比差异、回读最新版本，变更后核对目标及原有无关字段。若 XML 里有掩码或缺少关键配置，不将它原样写回。

```bash
xml=(-H 'Content-Type: application/xml; charset=UTF-8' --data-binary "@${xml_file:?}")
```

POST 返回超时、断连或结果不明时，先查询原目标状态，不自动重发。触发任务后默认停在受理结果。只有用户要求等待时才按[等待规则](remote-access-api.md#用户要求等待或跟随日志时)追踪。
