---
name: upgrade-project
description: 当用户要求评估或实施 JavaScript/TypeScript 项目升级、现代化、技术迁移、模板同步或项目标准化时使用。覆盖 Prettier/Oxfmt、ESLint/Oxlint、Jest/Vitest、CJS/ESM、pnpm latest、NestJS latest、SWC、Prisma Client、Docker 构建、.gitignore、AGENTS.md/CLAUDE.md 等内容，包含只评估项目差距和实际修改两种模式。
metadata:
  tags: 升级, 迁移, 重构, 工具链, javascript, typescript
---

## 目的

帮助评估或实施 JavaScript/TypeScript 项目的技术迁移、目标配置、项目规则和通用 workflow，同时避免把不相关的重构混入任务。先确认用户允许的操作范围和项目事实，再组合适用 references；只评估时不修改文件，允许执行时只做可验证的必要改动。

## 执行原则

1. **尊重任务模式。** 用户只要求评估时，只读取和比较，不修改文件、依赖、锁文件或 Git 状态。允许执行时也不得扩大到用户未授权的迁移或重构。
2. **以项目事实为准。** 编辑前检查脚本、直接依赖、锁文件、配置、提交前检查、项目说明和未提交改动。reference 提供目标基线，不覆盖用户要求或已经验证的项目差异。
3. **按职责组合 references。** 只读取本次任务匹配的入口；涉及多类资料时分别读取。多项迁移先确定执行顺序和每步验收点，避免前一项误删后一项仍需要的内容。
4. **先验证能力。** 修改命令或配置前，使用目标工具的帮助、版本或最小验证确认真实能力。命令、包名或配置字段不可用时，不编造替代方案。
5. **保持改动必要且集中。** 不混入无关的 lint、format、测试框架、模块系统、Docker、CI、IDE 或业务代码重构。
6. **追踪受影响调用方。** 脚本、配置或产物路径变化时，同步检查 Dockerfile、部署脚本、CI、husky、lint-staged、启动入口和项目文档中的实际引用。
7. **沿用项目工具链。** 根据锁文件使用现有包管理器；依赖、脚本或配置变化时同步维护锁文件和相关提交前检查。
8. **按风险验证。** 优先运行本次修改相关的局部检查，再按影响范围运行项目已有的类型检查、构建或测试。会修改文件的验证命令和需要幂等的操作按适用 reference 处理。

## 引用目录

`migrations` 记录迁移步骤，`profiles` 提供项目规则模板，`workflows` 提供跨框架流程和接口约定。需要对照 NestJS 或 React CSR 的实际配置时，读取下方的模板仓库。

### Migrations：技术迁移

- `references/migrations/prettier-oxfmt/index.md`：Prettier 到 Oxfmt。
- `references/migrations/eslint-oxlint/index.md`：ESLint 到 Oxlint。
- `references/migrations/jest-vitest/index.md`：Jest 到 Vitest；测试语义仍以目标项目的 `AGENTS.md` 或适用 profile 为准。
- `references/migrations/cjs-esm/index.md`：TypeScript 项目的 CommonJS/CJS 到 ESM。
- `references/migrations/pnpm-latest/index.md`：pnpm 自身升级到最新稳定版；包含版本选择、项目版本声明、依赖构建许可和锁文件兼容处理。
- `references/migrations/nestjs-latest/index.md`：NestJS 升级的唯一入口；先盘点现有校验方式并处理用户确认，再在同一目录读取依赖、Standard Schema 和验证资料。

### Profiles：项目规则

- `references/profiles/nodejs-backend/index.md`：普通 Node.js 后台项目 profile。任务涉及框架无关的 `AGENTS.md`、`CLAUDE.md`、测试分层或代码组织规则时读取。

### 框架目标配置

直接读取 [nestjs-template](https://github.com/whtthd/nestjs-template/tree/main) 的实际配置。已有本地检出时可读取本地文件，引用版本按本次任务选定。

- NestJS 配置见 `packages/api` 的 `package.json`、`tsconfig.json`、`nest-cli.json`、`.swcrc`、`prisma/schema.prisma`、`prisma.config.ts` 和 `pm2.config.cjs`。Docker 构建见根目录的 `api.Dockerfile`。
- React CSR + Vite 配置见 `packages/web` 的 `package.json`、`tsconfig.json`、`vite.config.ts`、`vitest.config.ts` 和 `test/setup`。Oxlint、Oxfmt 和 lint-staged 配置见仓库根目录。
- 同步 NestJS 或 React CSR 项目规则时，先读目标项目的 `AGENTS.md`，再参考模板的 [根目录约定](https://github.com/whtthd/nestjs-template/blob/main/AGENTS.md)、[API 项目约定](https://github.com/whtthd/nestjs-template/blob/main/packages/api/AGENTS.md)或 [Web 项目约定](https://github.com/whtthd/nestjs-template/blob/main/packages/web/AGENTS.md)。只采用目标项目已启用的工具链、校验方式和测试配置。
- 按目标项目的包管理器、目录结构和实际入口适配配置。模板仓库无法访问时，依据目标项目现有配置和适用迁移指南继续，注明无法核对的模板差异。

### Workflows：通用流程

- `references/workflows/docker-build/index.md`：Docker 构建、校验、镜像发布和部署脚本流程。Dockerfile 的具体实现以项目为准。
- `references/workflows/gitignore/index.md`：Git 忽略规则模板。
- `references/workflows/dependencies-latest/index.md`：升级全部直接依赖；包含最新稳定版本、peer dependency 和锁文件检查，pnpm 自身升级另行组合 pnpm migration。
