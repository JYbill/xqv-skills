# NestJS 升级到 latest 参考

## 适用场景

当用户要求把 NestJS 后台项目升级到最新版本，或明确提到以下内容时，使用这份参考：

- NestJS 升级、`nestjs latest`、`@nestjs/*` 升级；
- `useGlobalPipes()`、`ValidationPipe`、class-validator DTO、class-transformer、mapped types 或 Standard Schema；
- `source-map-support`、`--enable-source-maps`、Node.js source map；
- `package.json` 中的启动和类型检查脚本；
- `pm2.config.cjs` 的 Node.js 启动参数；
- `.swcrc`、`@swc/core`、`@swc/cli`、`@swc/helpers`、`compilerOptions.builder.type: "swc"`、`swcrcPath`；
- Prisma 7 `prisma-client-js` / `prisma-client`、`.prisma/client` 私有导入、源码目录生成、MariaDB adapter，或 Docker / NestJS SWC 编译后的 Prisma Client ESM 运行失败；
- NestJS Dockerfile 同步；
- Vitest 项目中清理 `tsconfig-paths`；
- 将一次 NestJS 升级经验沉淀成可复用流程。

升级已有 NestJS 直接依赖，并按实际兼容问题调整构建、启动和测试配置。切换校验体系、HTTP 适配器或同步 Dockerfile 时，按用户指定的范围执行。

## 版本判断与校验迁移门禁

开始升级前必须先搜索并统计：

- `useGlobalPipes()` 和全局、Controller、路由级 `ValidationPipe`；
- `class-validator`、`class-transformer`、`@nestjs/mapped-types` 的直接依赖与源码引用；
- class DTO 及各 Controller 的 `@Body()`、`@Query()`、`@Param()`、`@RawBody()` 校验现状；
- 已经使用的 Standard Schema、Zod Schema 和响应 serializer。

只要检测到全局 `ValidationPipe`，且用户没有明确授权迁移校验体系，就先报告影响路由数量和语义差异，并询问是否全量迁移到 `StandardSchemaValidationPipe` + Zod。确认前不得替换全局 Pipe、批量改 DTO、引入迁移代码，或移除旧校验依赖。用户选择保留现状时，只完成 NestJS 与相关依赖的兼容升级，并记录未迁移原因。

用户原始需求已经明确采用 Zod Standard Schema 时，视为确认完成。确认全量迁移后，必须同时处理全局 Pipe、全部受影响路由的 schema metadata、环境变量、旧依赖和测试，不能只改 `main.ts`；目标项目维护 `AGENTS.md` 时，还要按本次迁移采用的实际校验和序列化方式更新 Schema 约定。源版本与目标版本的兼容项统一维护在同目录 `dependencies.md`；Standard Schema 迁移读取 `standard-schema.md`。没有记录的版本组合先查官方迁移指南，再把稳定规则补回本目录，不再新增版本号子目录。

## 执行流程

1. 检查未提交改动、依赖与锁文件、启动脚本、Nest CLI 配置和测试入口。按项目实际使用情况核对 SWC、PM2、Prisma 生成器及 Docker 对构建产物的引用。
2. 按 [依赖与版本兼容](dependencies.md) 升级已有 NestJS 直接依赖。校验体系变更遵循上面的确认规则和 [Standard Schema 迁移说明](standard-schema.md)。Jest 到 Vitest、CJS 到 ESM 等迁移按用户指定的范围读取对应参考。
3. 检查本次升级涉及的源码映射、构建产物路径、Prisma Client 和测试路径别名。复用项目已有的启动方式和 `typecheck`，只调整升级导致失效的配置。
4. 需要同步 Dockerfile 时，读取 [模板仓库的 `api.Dockerfile`](https://github.com/whtthd/nestjs-template/blob/main/api.Dockerfile)，沿用项目的构建和部署约定。
5. 用项目现有包管理器更新锁文件，按 [验证命令](commands.md) 核对构建及受影响的功能。

## 最终报告

最终报告必须记录：是否检测到全局 `ValidationPipe`、用户选择、实际迁移范围、未迁移项及原因。还要列出 NestJS 目标版本、主要兼容处理、依赖与锁文件状态、实际执行的验证及未通过项；不得把未经验证的命令写成已通过。

## source-map-support 处理

迁移到 Node.js 原生 source map 时，沿用项目的启动脚本和构建产物入口。直接用 Node.js 启动的脚本使用 `--enable-source-maps`，由 PM2 启动时在对应应用的 `node_args` 中启用。确认覆盖实际启动入口后，删除 `source-map-support`、`@types/source-map-support` 及 [注册代码](source-map-support.md)。

## nest-cli.json 处理

NestJS latest 模板要求构建前清理旧输出目录，避免历史 dist 文件残留影响 Docker 镜像和本地构建结果。

目标配置：

```json
{
  "compilerOptions": {
    "deleteOutDir": true
  }
}
```

处理规则：

- `deleteOutDir` 已是 `true`：保留。
- `deleteOutDir` 为 `false` 或缺失：改为 `true`。
- 处理 `deleteOutDir` 时不顺手重排 `nest-cli.json`，也不改 assets / sourceRoot；SWC builder 只按下一节规则处理。

## tsconfig rootDir 处理

NestJS latest 的 `tsconfig.json` 模板不要写 `compilerOptions.rootDir`。在 Nest CLI 的 SWC 构建链路中，`rootDir` 是否存在会影响 `@swc/cli` 的 `stripLeadingPaths`，从而改变产物路径结构：不写 `rootDir` 时标准 `sourceRoot: "src"` 通常输出 `dist/main.js`，写 `rootDir: "."` 时通常输出 `dist/src/main.js`。

处理规则：

- 新建或同步模板时，不新增 `rootDir`。
- 默认启动入口按无 `rootDir` 的产物结构写为 `dist/main.js`。
- 如果项目既有 `rootDir` 且启动脚本、PM2、Docker 已明确依赖 `dist/src/main.js`，先按项目事实保留；不要为了套模板静默删除后留下坏启动脚本。
- 如果决定删除既有 `rootDir`，必须同步所有启动入口和构建产物引用，并在汇报中说明产物路径从 `dist/src/main.js` 变为 `dist/main.js`。

## NestJS SWC 配置处理

NestJS 项目使用 SWC builder 时，`.swcrc` 需要保留 NestJS 装饰器和元数据配置。配置参考 [模板仓库的 `.swcrc`](https://github.com/whtthd/nestjs-template/blob/main/packages/api/.swcrc)。

处理规则：

- `nest-cli.json` 已使用 SWC builder：保留 builder，并确保 `options.swcrcPath` 为 `".swcrc"`。
- 用户明确要求启用 NestJS SWC builder：设置 `compilerOptions.builder.type: "swc"`，并写入 `options.swcrcPath: ".swcrc"`。
- `.swcrc` 使用 `parser.syntax: "typescript"`、`parser.decorators: true`、`transform.legacyDecorator: true`、`transform.decoratorMetadata: true`。
- `.swcrc` 的 `module.ignoreDynamic` 设置为 `true`，保留动态 `import()`；不要再显式配置 `jsc.parser.dynamicImport`。
- `.swcrc` 使用 `jsc.externalHelpers: true` 时，确认 `@swc/helpers` 在运行时可用。服务端项目通常放在 `dependencies`。
- `module.type: "nodenext"` 适合 ESM / NodeNext 项目；迁移到非 NodeNext 项目时先读取 `tsconfig` 和 `package.json.type`，不要借 SWC 配置整理顺手做 ESM 迁移。

## Prisma 7 ESM TypeScript Client 处理

旧项目仍通过 `prisma-client-js` 生成 Client，或从 `.prisma/client` 私有目录导入时，将生成器、源码导入和构建产物作为一次迁移。配置参考 [模板仓库的 Prisma Schema](https://github.com/whtthd/nestjs-template/blob/main/packages/api/prisma/schema.prisma) 和 [Prisma CLI 配置](https://github.com/whtthd/nestjs-template/blob/main/packages/api/prisma.config.ts)。

1. 将 provider 改为 `prisma-client`，把 Client 生成到源码目录。按该 `schema.prisma` 的实际位置计算相对 `output`，已采用合适输出目录时沿用原路径。ESM 项目设置 `moduleFormat = "esm"`、`generatedFileExtension = "ts"` 和 `importFileExtension = "js"`。
2. 将运行时和类型导入改到生成 Client 的公开入口，保留运行时 `.js` 后缀。按当前 Prisma adapter 的构造参数类型配置连接。MariaDB adapter 使用对象配置时，从已校验的环境配置传入连接字段。
3. 让生成目录参与 SWC 或 TypeScript 编译，同步 Git、Docker、lint、format 和 coverage 排除项。保留锁文件和已纳管的数据库迁移文件。沿用项目已有的环境变量加载方式，在 Docker 编译前生成 Client，并移除生产阶段对旧 `node_modules/.prisma` 的复制。
4. 运行项目已有的 Prisma 生成、类型检查和构建命令，检查生成代码的内部导入是否使用 `.js`，再用 Node.js 导入对应的编译产物。有生产镜像时，构建并运行容器，验证 HTTP 入口。

迁移范围限于生成器、导入、adapter 和构建链路。遇到 `ERR_INVALID_MODULE_SPECIFIER` 或 `ERR_MODULE_NOT_FOUND` 时，核对生效的 schema、生成目录、导入路径和旧构建产物。

## Vitest 项目的 tsconfig-paths 清理

按 [路径解析引用检查](tsconfig-paths.md) 核对 `tsconfig-paths` 的直接依赖和调用方。只被已停用的 Jest 或 ts-node 测试链路使用时，移除依赖和残留引用。启动脚本或其他现有入口还在使用时，保留依赖，直到对应入口完成迁移。

## Dockerfile 模板处理

用户要求同步 NestJS Dockerfile 时，读取 [模板仓库的 `api.Dockerfile`](https://github.com/whtthd/nestjs-template/blob/main/api.Dockerfile) 和 [Docker 构建流程](../../workflows/docker-build/index.md)。沿用目标项目已有的 Dockerfile 入口、架构、构建脚本和启动方式。模板按 workspace 安装依赖，独立应用按自己的目录结构调整。

- 核对构建、校验及生产阶段与调用脚本使用的 target 一致。启用覆盖率产物导出时，从实际测试阶段复制对应目录。
- 使用 Prisma 时，按上方的 Client 迁移规则核对生成和复制步骤。构建所需变量由项目现有配置提供，避免为生成过程伪造数据库连接串。
- 保持生产阶段只包含运行所需的依赖和产物。系统依赖、进程管理器与运行端口以目标项目为准。

## 验收标准

迁移完成后至少确认：

- 已有 `@nestjs/*` 直接依赖已升级到 latest，依赖分区未被无故改变。
- 纳入源码映射迁移时，实际启动入口已启用原生 source map，旧依赖和注册代码已清理。
- 启动和类型检查继续覆盖项目原有入口及项目引用。
- `nest-cli.json` 的 `compilerOptions.deleteOutDir` 为 `true`。
- NestJS latest `tsconfig.json` 模板没有新增 `compilerOptions.rootDir`；启动入口与实际产物路径一致。
- NestJS 项目使用 SWC builder 时，项目的 `.swcrc` 已按实际构建配置核对，`nest-cli.json` 通过 `swcrcPath: ".swcrc"` 指向它，并且 `module.ignoreDynamic` 为 `true`。
- 如果项目使用 Prisma 7 ESM TypeScript Client，旧 `prisma-client-js` 私有目录和私有导入已清理，generator、源码导入、adapter、排除项与 Docker 已同步；重新生成、构建、直接导入和生产容器 smoke 均通过。
- 清理了已停用的测试路径解析插件和引用，并核对仍在使用的入口。
- 锁文件已随包管理器命令更新。
- 如果用户要求同步 Dockerfile，构建脚本引用的阶段名、覆盖率产物路径和生产启动入口均已核对。
- 已运行 `typecheck`、`build` 和必要测试，或明确说明跳过原因 / 失败原因。
- 未混入 lint、format、ESM、Docker 或业务逻辑重构等非本阶段改动。

## 模板文件

迁移过程资料位于同目录：依赖与版本兼容见 `dependencies.md`，校验体系迁移见 `standard-schema.md`，source-map-support 清理示例见 `source-map-support.md`，tsconfig-paths 搜索模式见 `tsconfig-paths.md`，验证命令见 `commands.md`。NestJS 配置与项目约定见 [模板仓库](../../../SKILL.md#框架目标配置)，Docker 构建与发布见 [Docker 构建流程](../../workflows/docker-build/index.md)。

## 官方依据

- [NestJS migration guide](https://docs.nestjs.com/migration-guide)
- [NestJS validation](https://docs.nestjs.com/techniques/validation)
- [NestJS configuration](https://docs.nestjs.com/techniques/configuration)
- [Zod API](https://zod.dev/api)
