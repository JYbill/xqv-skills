---
name: jenkins
description: 通过 Jenkins 官方 Remote Access API 和 curl 访问已授权的 Jenkins 控制器，查询任务、视图、队列、流水线阶段、构建、日志、参数、Revision、测试报告、制品、节点和插件，排查凭据引用、测试 GitHub 连接，或在明确授权后更新凭据、管理任务、审批、节点与控制器配置；需要排查连接、认证、权限和构建状态时使用。
metadata:
  requires:
    bins: ["curl", "python3"]
---

# Jenkins

使用 `curl` 调用 Jenkins Remote Access API，不下载或使用 `jenkins-cli.jar`，不增加包装脚本。

## 操作范围

- 凭据元数据及引用、连接、身份、任务、构建、日志和制品查询属于只读操作。
- 更新密钥或到期说明、触发或重跑构建、修改配置、停止或删除构建等写操作，须在用户明确授权的动作和目标范围内执行。已有明确授权不重复索要确认。
- 修改或验证流水线前，先读取目标仓库适用的 Git、CI 或部署规范，再核对 Jenkins 的实际任务配置和插件能力。

## 执行流程

执行请求前读取 [Remote Access API 参考](references/remote-access-api.md) 的环境、认证和只读检查部分，再按任务读取查询、触发、等待或配置修改部分。验证 Webhook 时读取[投递验证](references/remote-access-api.md#webhook-投递验证)。

1. 确定控制器（`JENKINS_URL`）和预期用户。优先读取当前进程的环境变量，缺失或为空时按参考文档从目标项目的 `mise.toml` 和 `mise.*.toml` 补齐。
2. 选择凭据并准备临时 curl 配置，再通过 `/whoAmI/api/json` 验证身份。`/login` 和 `X-Jenkins` 仅作为辅助诊断。
3. 已有准确任务 URL 时，直接核对控制器、任务全名和类型。同一操作内复用已核实的 URL，目标不明确时再逐级查询 Folder。
4. 按授权执行操作。密码认证的写请求复用获取 crumb 时的 cookie；文件放入系统临时目录，每次操作独立创建并在结束时清理，不跨任务持久化。
5. 输出控制器、目标任务或凭据 ID、HTTP 状态和必要的构建号、结果、Revision 或日志证据。密钥、cookie、crumb、敏感参数不得输出。

## curl 操作索引

先读[公共参数与目标选择](references/curl.md)，再按任务选择模板。Jenkins 按对象暴露接口，插件及权限会改变可用操作。优先核实目标对象的 `/api/`、action 和表单。审批、扫描、触发 SCM 轮询、修改节点、安装插件及控制器维护都要核对授权和影响范围。

| 参考 | 用途 |
| --- | --- |
| [任务、目录与视图](references/jobs.md) | 发现任务、参数、配置 XML、复制、重命名、启停与视图管理 |
| [触发、队列与 Pipeline](references/pipeline.md) | 参数构建、队列取消、阶段诊断、人工输入、重跑与停止 |
| [构建、版本与制品](references/builds.md) | 历史分页、Git SHA、变更、控制台、JUnit、指纹、保留与删除 |
| [节点与执行器](references/agents.md) | 标签容量、排队、节点配置、临时离线与连接 |
| [凭据管理](references/credentials.md) | 查询凭据、排查引用、通过密码弹窗更新 GitHub Token、维护到期说明、测试连接 |
| [控制器与插件](references/controller.md) | 版本、身份、插件依赖、更新中心、静默与安全重启 |

## 触发、停止与删除

- 默认触发只发送请求。HTTP 201/202 表示请求已被接受，不代表构建已开始或成功；有 `Location` 时提供队列地址。
- 默认不查询队列、不等待构建、不跟随日志。用户本次请求已包含等待或日志跟随时，按参考文档执行，无需另行确认。
- 完整重跑、Declarative Pipeline 阶段重启和 Replay 是不同操作；先根据用户意图及目标构建实际 action 选择接口，不把 Replay 当作通用重跑。
- 普通“停止构建”只执行标准 `/stop`。`/term`、`/kill` 和删除构建的破坏性更高，必须分别符合参考文档中的前置条件和授权要求，不自动升级。
- POST 响应不明确或连接中断时不自动重试，避免重复触发。
- 目标 API 不可访问、身份不符、缺少所需权限，或无法唯一对应目标时，停止依赖该信息的操作，报告已确认的证据及缺失信息。
