# 独立 CLI 的常用路径

本机验证基线为 [CLI 0.2.0-beta.4](https://github.com/cocos/cocos-cli/tree/0de21fba4b1c49a0db731bf19a64cd93aa67b64a) 与 [引擎 4.0.0-beta.4](https://github.com/cocos/cocos4/tree/89607533e7a7ccb84acffe21a4769568924ea768)。版本变化时先看本机 `cocos --help` 和对应子命令的帮助，再查同版本的 [命令文档](https://github.com/cocos/cocos-cli/blob/main/docs/zh/commands.md)。

## 环境与版本

在游戏工程根目录使用以下命令。只查询默认引擎时可在工程外运行 `cocos doctor`。

```sh
P="$PWD"
command -v cocos
cocos --version
cocos doctor --project "$P"
cocos engine list
```

- 本机 `bin/cocos` 包装脚本固定 Node.js 22.17.0，并优先使用 CLI 仓库的 TypeScript。交互终端通过 mise，其他进程也可通过 `~/.local/bin/cocos` 调用。找不到时先试 `mise exec -- cocos --version`，再查包装脚本、实际路径和 `dist/entry/cli.js`。不要把 npm 同名的第三方包当作官方工具安装。
- doctor 只检查身份、版本和必要文件。遇到 `Revision: unrecorded`，需要复现时分别在 CLI 与引擎目录执行 `git rev-parse HEAD`。若要临时指定 SDK，用 `cocos --engine-path "$SDK" doctor --project "$P"`，后续构建使用相同选项。检查项目 engineSdk.path、CLI 根目录 config.local.json 的 enginePath 和默认 packages/engine，优先级依次降低。
- 仅在需要安装或修复时看 [官方源码构建说明](https://github.com/cocos/cocos-cli#installation)。已有完整 SDK 用 setup:cli，引擎源码用 setup:dev。遇到 glslang.js 缺失，先对照 repo.json 核对 native/external 引用与下载状态。不要把重装、切换提交或清空项目缓存作为常规检查。

## 新工程

从父目录开始，目标选未使用的路径。类型可选 2d 或 3d。

```sh
P="$PWD/my-game"
cocos --no-interactive create --project "$P" --type 3d
cocos doctor --project "$P"
```

本版 create 只生成工程骨架。检查 assets、入口场景和实际脚本；缺场景时按[场景工具示例](development.md)创建。不要依靠再次 create 补齐文件。已有项目先看 package.json 中的脚本、构建配置和 CI 用法。

## 构建与预览

按需求选一个目标。需要验证两个平台时串行执行，避免同一项目的导入和构建并发写入临时目录。

```sh
cocos --no-interactive build --project "$P" --platform web-mobile
cocos --no-interactive build --project "$P" --platform web-desktop
```

多个场景时先确认入口。以已有配置为准，命令行同名选项会覆盖配置。下面只适用于刚生成的测试工程，示范从真实 meta 读取 UUID，明确只打包一个场景。多场景项目保留所有按需切换的场景及其原有分包关系。

```sh
config_dir="$(mktemp -d)"
node -e '
const uuid = JSON.parse(require("node:fs").readFileSync(process.argv[1], "utf8")).uuid
if (!uuid) throw Error("Missing scene UUID")
console.log(JSON.stringify({startScene:uuid, scenes:[{url:"db://assets/Arena.scene",uuid,bundle:""}]}))
' "$P/assets/Arena.scene.meta" > "$config_dir/desktop.json" &&
cocos --no-interactive build --project "$P" --platform web-desktop --build-config "$config_dir/desktop.json"
```

检查退出码、日志中的实际 Build Dest、入口 HTML 和修改过的资源是否来自本次构建。默认移动端产物可这样启动，桌面端替换目标目录。使用空闲端口，只绑定本机，验收后结束自己启动的服务。

```sh
python3 -m http.server 8080 --bind 127.0.0.1 --directory "$P/build/web-mobile"
```

访问 `http://127.0.0.1:8080/`，检查首场景、脚本产生的可见状态、关键输入和重开。查看控制台异常、资源请求和画布实际画面。HTTP 200 或 canvas 存在不能证明游戏已运行。测试场景应让相机对准目标，避免只检查节点存在却忽略出画或遮挡。

## 构建问题定位

- **TS2688 但构建成功**。本版内部检查直接指定 temp/tsconfig.cocos.json，可能找不到相对声明路径。先查 temp/declarations 下的 cc、cc.env、cc.custom-macro 和 jsb 声明，再运行项目自己的类型检查。测试工程的根 tsconfig.json 继承 ./temp/tsconfig.cocos.json，使用匹配的 TypeScript 5.9.3 执行 `tsc --noEmit -p tsconfig.json`。本机测试工程设置了 skipLibCheck，业务代码通过；关闭该选项后引擎声明仍有 TypedArray、Map 等错误。分别报告内部错误和独立检查结果，不手改生成文件或关闭检查来消除报错。
- **TS5108 或 TS18003**。前者先查构建进程实际使用的 tsc 版本，本机全局 TS 7 与旧配置不兼容。后者查 assets 下是否确有源码及 include 是否匹配。两者都不要靠重复打包解决。
- **场景选错或旧资源仍在**。查 startScene 和 scenes 是否回退到默认值，核对 UUID、实际输出目录、缓存和网络请求。关注首次报错，避免只看最后一条成功消息。
- **目标平台缺失**。核对当前 SDK 的平台插件和 CLI 的 src/core/builder/platforms。本版开源 CLI 有 Web 构建器，未内置微信和抖音构建器。移动 Web 包不能直接作为小游戏上传。按 [PinK 指南](https://www.cocos.com/post/pinkreadme)核对平台支持，再分别在对应开发者工具和真机验证。不要将 Creator 的平台参数照搬给独立 CLI。
