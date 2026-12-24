# Jenkins 凭据管理

先按[认证与只读检查](remote-access-api.md)核对身份，再使用 [curl 公共参数](curl.md)。区分登录 Jenkins 的凭据和 Jenkins 保存的 GitHub Token。只问用途时只查元数据与引用，不打开密钥编辑表单、不发起外部连接测试。

## 查找凭据和引用

从目标控制器或 Folder 的 Credentials 页面确认存储位置、域、ID 和类型。同一 ID 可能出现在多个位置。以下路径适用于系统凭据库的全局域，其他位置按实际链接查询。

```bash
curl -q "${get[@]}" "$base/credentials/store/system/domain/_/api/json?tree=credentials[id,typeName,displayName,description]"
curl -q "${get[@]}" "$base/manage/configure"
```

每次请求后先从响应中提取需要的字段。描述可能含敏感信息，不整段输出。按以下证据区分直接引用、可能的间接使用和未覆盖范围。

- 凭据详情页的 Usage 只包含插件上报的使用记录。记录为空时仍要检查配置。
- 在 System → GitHub Servers 中逐项核对 API URL、实际选中的 credentialsId 和 Manage hooks。候选列表出现某个 ID 不代表已选中。关闭自动管理 Webhook 也不能排除提交状态回传。
- 按[任务与目录](jobs.md)逐层检查 Folder、多分支父任务及分支配置。核对 SCM、凭据绑定和内联脚本中的 ID。单独检查 GitHubCommitStatusSetter 等插件调用，仅凭插件名称不能确定它使用哪份凭据。
- 对外部 Jenkinsfile、共享库和动态选择的 ID，在可访问范围内追查实际取值。说明检查数量、不可访问项及未确认的调用。GitHub Token 名称、账号或到期日期相似都不能证明密钥相同。

## 更新 Secret text

仅在用户明确授权更新指定凭据后执行。下述表单适用于已验证的 StringCredentialsImpl。用户名密码、SSH 私钥等类型需另核对各自表单。

1. 从凭据详情页的 Update credential 按钮读取实际地址。已见版本使用相对路径 `updateDialog`，表单 POST 到同一凭据下的 `updateSubmit`。按页面解析并核对同源地址，不猜测 `/update`。确认类型、作用域、ID、描述及提交字段。
2. 在 macOS 上通过 Python 子进程捕获 `osascript` 的 `display dialog … default answer "" with hidden answer` 返回值。弹窗标明控制器和凭据 ID。取消、空值或无法安全输入时停止。不要让用户在聊天中粘贴密钥。禁止将密钥写进命令行参数、日志、文件或工具输出。
3. 用户授权验证 GitHub 账号时，可在写入前通过目标 GitHub API 的 `GET /user` 核对登录名。只向已确认的 HTTPS API 地址发送 Token，不跟随重定向。用独立的 curl 请求，通过标准输入传认证头，不携带 Jenkins 认证信息。验证失败或账号不符时不写入。
4. 按[POST 请求准备](remote-access-api.md#post-请求准备)处理 crumb 和 cookie。提交前重新读取表单，遇到并发修改时停止。保留 `stapler-class`、`scope`、`id` 和 `description`，只替换 `secret`。若同时获准维护到期说明，按用户提供或服务端确认的到期日替换对应日期，保留其他文字。日期未知时保留原文并提示可能过时。
5. 按实际表单将上述字段组成 JSON，再将 `json` 和 `Submit=Save` 编码为表单数据。通过子进程标准输入交给 `curl --data-binary @-`，不打印请求体或原始响应。不要使用任务 XML 更新接口。响应不明确时先回读，不自动重发。
6. 回读并核对 ID、作用域、类型和描述。重定向或加密字段变化都不足以单独证明新 Token 有效。用户要求测试时继续下节。

## 验收 GitHub 连接

在目标 GitHub Server 的 Test connection 按钮读取 descriptor URL、method 和 with 参数，确认所选 ID 对应本次目标。已见版本使用以下 POST，执行前按当前页面核实路径及上下文，复用同一认证会话。

```bash
curl -q "${post[@]}" \
  --data-urlencode "apiUrl=${api_url:?}" \
  --data-urlencode "credentialsId=${credential_id:?}" \
  "$base/manage/descriptorByName/org.jenkinsci.plugins.github.config.GitHubServerConfig/verifyCredentials"
```

测试使用 Jenkins 中保存的凭据，无需再次传入 Token。检查 HTTP 状态、响应中的成功标记（如 `class="ok"` 和 `Credentials verified`）及返回账号。HTTP 200 也可能包含校验错误。分别报告保存结果和连接结果。测试失败时说明已写入的状态，不自动回滚或触发构建。连接成功只证明该账号通过认证，仓库权限、状态回传和 Webhook 投递需分别验证。
