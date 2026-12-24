# 场景编辑与游戏代码

## 无界面编辑

需要持久化节点、预制体或组件时，先查项目是否已有连接到正确工程的 MCP。独立 CLI 的场景能力通过 MCP 暴露，不能把工具名直接当成 shell 子命令。

```sh
P="$PWD"
cocos start-mcp-server --project "$P" --port 9527
```

检查日志中的项目、实际监听地址和场景进程状态。使用空闲端口及本机回环地址。连接日志给出的 HTTP MCP 端点，通常是 `http://127.0.0.1:9527/mcp`。先初始化会话并调用 `tools/list`，按返回的工具名和 inputSchema 发出 `tools/call`。不要仅凭服务启动就声称当前客户端已连接。任务结束后仅关闭自己启动的测试进程。

以下是本机 Beta 版在临时项目实测的操作。每行是工具名和 arguments。先确认当前会话没有用户尚未保存的改动。创建步骤只用于不存在的场景和节点；已有内容应先查再改。场景创建后以返回的 assetUrl 为准。

```text
scene-create {"options":{"baseName":"Arena","templateType":"3d","dbURL":"db://assets"}}
scene-open {"options":{"dbURLOrUUID":"db://assets/Arena.scene"}}
scene-query-current {}
scene-create-node-by-type {"options":{"path":"/","name":"Probe","nodeType":"Cube","workMode":"3d"}}
scene-save {}
scene-close {}
scene-open {"options":{"dbURLOrUUID":"db://assets/Arena.scene"}}
scene-query-node {"options":{"path":"/Probe"}}
```

- 每次核对 MCP 的 isError 和返回内容中的 result.code、data。本版成功码为 200。写入超时先查状态，避免重试生成重复节点。重新打开后核对节点 ID 和属性，再检查场景和 meta 差异。
- 组件、预制体、材质与资源操作以当前工具清单为准。遇到不认识的序列化字段先读项目同类资产，避免批量替换场景 JSON 中的 ID。纯运行时生成不需要启动 MCP，创建的对象仍需挂入正确父节点并检查相机可见层。
- 在 [CLI 的场景端到端测试](https://github.com/cocos/cocos-cli/blob/main/e2e/mcp/api/scene.e2e.test.ts) 查对应版本的参数与返回结构。测试使用临时工程和独立端口，避免在真实关卡试写。

## 资源与协作

- 按已有功能或加载时机组织资源。多个页面或关卡反复出现、结构稳定的对象可提成 Prefab，实例只保留差异。共享组件暴露明确属性，减少跨层按节点名字查找。小项目不强制引入框架、全局事件总线或统一目录模板。
- 移动或重命名时优先使用资源工具；文件系统操作要把资产和原 .meta 一起移动，目录对应的 .meta 也要处理。复制为独立资产要生成新身份。移动后检查路径加载、序列化引用、预制体覆盖、图集子资源和包归属。丢失引用先查版本库中的原 UUID，避免删除所有 .meta 重建。
- 从 Blender 导出的模型先以一个样本核对比例、朝向、原点、骨骼、动画片段和材质，再批量导入。区分源文件与发布资产，避免将 .blend、未使用贴图和中间产物一起打包。重导入后复查动画绑定及模型在实际相机中的表现。
- 复用 [社区的目录与预制体经验](https://forum.cocos.org/t/topic/178418) 和 [Creator 的 meta 说明](https://docs.cocos.com/creator/3.8/manual/zh/asset/meta.html) 时，只借鉴组织与引用原则。具体导入规则和工具参数按目标引擎核对。

## 生命周期与性能

- 配对管理订阅和释放。只在启用时生效的监听在 onEnable 注册、onDisable 解除，同一回调和目标成对使用。区分暂时隐藏、回收到对象池与真正销毁。异步加载完成时核对对象仍有效、请求仍属于本轮，防止旧回调改写重用后的节点。
- 动态加载的资源指定持有者。跨场景长期保留时按实际所有权配对 addRef 和 decRef，已有资源管理器代管时不要重复计数。关闭界面前检查共享依赖，避免强制释放其他实例仍在用的贴图、材质或音频。通过重复进入、退出和重开观察是否持续增长。参考 [资源释放说明](https://docs.cocos.com/creator/3.8/manual/zh/asset/release-manager.html) 与 [COCOS 4 Asset 实现](https://github.com/cocos/cocos4/blob/89607533e7a7ccb84acffe21a4769568924ea768/cocos/asset/assets/asset.ts)。
- 移动端先测首屏下载量、首个可操作时间和高负载帧耗时。频繁创建销毁引起卡顿时再池化，取出时复位生命值、目标、计时器、动画和特效。渲染瓶颈再查材质切换、透明叠加、同屏骨骼数量和批次。按目标真机复测，不照搬其他游戏的数量阈值。
- 对生存游戏，测试普通波次、怪物和弹幕峰值、升级暂停、切后台恢复以及连续重开。验证同一输入不会重复生效、暂停期间不生成额外敌人、旧局回调不会带到下一局。可参考[腾讯光子的 3D 小游戏实践](https://www.cocos.com/post/7c792a8279211dece3b4df04719c818a)选择测量场景。
