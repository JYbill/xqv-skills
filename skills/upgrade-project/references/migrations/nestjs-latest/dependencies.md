# NestJS latest 依赖与兼容处理

## 版本与兼容规则

- 将项目已有的 `@nestjs/common`、`@nestjs/core`、HTTP platform、`@nestjs/config`、`@nestjs/testing`、CLI 和 schematics 升到相互兼容的最新稳定版本，保持原有 dependencies / devDependencies 分区。
- 从 NestJS 11 升级到 12 时，确认项目运行时和构建产物支持 ESM；若项目仍是 CommonJS，把模块系统迁移列为独立风险，不在依赖报错后临时混改。
- 检查 Redis、CLS、Prisma、Swagger 等 Nest 扩展包的 peer 范围。模板或脚手架中已经注册的预置能力即使当前没有消费者也必须保留并验证；普通业务项目只有在用户授权清理、确认没有消费者且不承担模板职责时才可移除。存在消费者时应升级、替换或适配。
- 上游尚未声明目标 NestJS 或基础依赖版本，但模板明确要求保留且类型检查、构建和应用初始化均通过时，可以使用 pnpm 按父包限定的 `peerDependencyRules.allowedVersions` 记录兼容例外。例外必须精确到产生旧 peer 范围的包，不使用全局 `allowAny`，上游发布兼容版本后应删除例外。
- 升级 TypeScript 主版本前，核对项目使用的 Nest CLI 和 schematics 的兼容范围，并实际运行项目的 Nest CLI 构建。
- Prisma 7 的 ESM 项目若仍使用 `prisma-client-js` 并从 `.prisma/client` 私有路径导入，按 [Prisma Client 迁移步骤](index.md#prisma-7-esm-typescript-client-处理) 改为源码目录中的 `prisma-client` TypeScript 产物，由 Nest/SWC 一起编译；同步合法源码导入、adapter、生成目录排除项和 Docker，生产镜像不再复制 `.prisma` 目录。
- Standard Schema + Zod 是 NestJS 12 的可选迁移。只有用户确认后才新增 Zod，并在无引用后移除 `class-validator`、`class-transformer`、`@nestjs/mapped-types`；具体规则读取 `standard-schema.md`。
- 预发布版不算默认目标。Prisma CLI、Client 和 adapter 等成组包必须保持同一稳定版本。
- 升级全部直接依赖的通用流程读取 `../../workflows/dependencies-latest/index.md`。

## 依赖升级命令模板

从 `package.json` 读取已有的 NestJS 直接依赖，保持原依赖分区。HTTP 适配器沿用项目现有选择，切换适配器时按本次任务的目标处理。

开发依赖示例：

```bash
pnpm add -D @nestjs/cli@latest @nestjs/schematics@latest @nestjs/testing@latest
```

NestJS SWC builder 依赖示例。项目已使用或用户要求启用 SWC builder 时再处理，不要给非 SWC 项目盲目新增：

```bash
pnpm add -D @swc/core @swc/cli
```

如果 `.swcrc` 使用 `externalHelpers: true`，服务端运行时通常需要：

```bash
pnpm add @swc/helpers
```

如果项目只在测试转换中使用 SWC，或已有构建工具间接提供 helper，先按项目事实判断依赖分区，并在汇报中说明。

如果项目使用 npm、yarn 或 bun，按锁文件替换为对应命令，并保持 dependencies / devDependencies 分区。

## 移除依赖命令模板

pnpm：

```bash
pnpm remove source-map-support @types/source-map-support
```

确认 `tsconfig-paths` 只服务于已停用的测试链路后，可以移除：

```bash
pnpm remove tsconfig-paths
```

npm：

```bash
npm uninstall source-map-support @types/source-map-support
npm uninstall tsconfig-paths
```

yarn：

```bash
yarn remove source-map-support @types/source-map-support
yarn remove tsconfig-paths
```

bun：

```bash
bun remove source-map-support @types/source-map-support
bun remove tsconfig-paths
```

只运行和当前项目事实匹配的命令。没有安装的包不要强行移除；已由其他包传递依赖带入的包不需要从锁文件里手工删除。
