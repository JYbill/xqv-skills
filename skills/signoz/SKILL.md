---
name: signoz
description: 通过 SigNoz HTTP API 和 curl 查询服务、日志、Trace、Span、指标和基础设施，管理告警、通知渠道、仪表盘、成员、密钥、Logs Pipeline 与数据采集。适用于排查慢 SQL、BullMQ RPC 耗时、接口错误、容器资源异常和 SigNoz 访问问题。
metadata:
  requires:
    bins: ["curl"]
---

# SigNoz

直接用 curl 查询已授权的 SigNoz 实例。无需额外的 SigNoz CLI 或包装脚本。以下进阶示例用 jq 处理 JSON。

## 操作范围

- 排查默认只读。按操作含义判断风险，POST 既可能是查询，也可能创建资源或发送通知。
- 修改、删除、公开分享、发送测试通知及凭据操作只按用户明确授权的实例、目标和动作执行。先核对目标和当前状态，已有授权不重复询问。
- 使用 SigNoz Web 服务的地址和服务账号 API Key。OTLP 的 4317、4318 端口用于上报，不能用来查询。
- 日志正文、SQL、请求参数可能含个人信息或凭据。只返回排查所需的脱敏片段、时间、服务名和 Trace ID。

## 执行流程

1. 先读 [环境与认证](references/http-api.md#环境与认证)。优先用当前进程的 `SIGNOZ_URL` 和 `SIGNOZ_API_KEY`，缺项从当前项目根目录的 `mise.toml` 补齐。
2. 按用户指定的环境、服务和时间范围查询。未指定时间时先查最近 30 分钟。服务名、字段或标签不确定时，先查[服务与字段](references/http-api.md#服务与字段)。
3. 按问题选模板。查异常先看[日志](references/http-api.md#日志)，拿到 Trace ID 后查[调用链与慢操作](references/http-api.md#调用链与慢操作)。分析趋势用[指标](references/http-api.md#指标)。核对监控配置用[告警规则与仪表盘](references/http-api.md#告警规则与仪表盘)。
4. 查询同时核对 HTTP 状态、响应类型、JSON 业务状态和 `data.warning`。有字段歧义、无数据或响应不符合预期时查[查询排错](references/troubleshooting.md)。
5. 管理操作按下表选择参考。写入后通过详情或列表核实结果。超时或断连时先回查，避免重复创建或通知。
6. 报告查询范围、结论和关键证据。区分空结果、无权限、查询失败和数据截断。采样过的 Span 仅代表已上报数据。

## 按任务查阅

先读[扩展模板约定](references/http-api.md#扩展模板约定)，再按需打开对应文件。

| 模块 | 主要操作 |
| --- | --- |
| [日志管道](references/logs-pipelines.md) | 备份、预览、合并整份配置、发布、回读与回退 |
| [查询排错](references/troubleshooting.md) | 字段歧义、响应解析、跨信号关联、采集延迟与内置数据库面板 |
| [数据查询与导出](references/signals.md) | 字段、日志、Trace、Span、火焰图、瀑布图、PromQL、AI 调用 |
| [主机与指标](references/infrastructure.md) | 主机、Kubernetes、指标用量、元数据、指标缩减规则 |
| [告警与通知](references/alerts.md) | 当前告警、规则、触发历史、通知渠道、路由、维护窗口 |
| [仪表盘与视图](references/dashboards.md) | 仪表盘、分享、锁定、收藏、保存的视图、快速过滤器 |
| [成员与权限](references/access.md) | 权限检查、组织、成员、角色、服务账号、密钥、认证域 |
| [采集与数据处理](references/ingestion.md) | 上报密钥、限额、字段索引、Span 属性映射 |
| [平台与集成](references/platform.md) | 健康检查、配置、功能开关、云集成、订阅、许可证 |
| [旧版接口](references/legacy.md) | 只用于识别旧版本请求和迁移，不作为新请求的首选 |
