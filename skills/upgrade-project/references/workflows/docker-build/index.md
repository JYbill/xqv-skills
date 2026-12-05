# Docker 构建与部署参考

## 适用场景

当用户要求整理、迁移或统一后台项目的 Docker 构建、镜像发布、部署脚本或容器构建流程时，使用这份参考。

常见触发信号：

- 项目存在 `docker-build.sh`、`*.Dockerfile`、`.dockerignore`、`pm2.config.cjs` / `pm2.config.js`。
- 用户提到 Docker 构建、镜像发布、部署脚本、`deploy:docker`、`.dockerignore`、`docker build`、`docker push`、`images.tar`。
- 用户要求把 Dockerfile 或部署流程沉淀成项目标准。

## 修改范围

仅调整构建阶段时，定位现有 `docker build` 调用，沿用项目的 Dockerfile 选择方式、构建参数和镜像名。参数解析、镜像 tag、registry 登录、push、save 和脚本权限按用户指定的范围处理。

NestJS 的脚本实现参考 [模板仓库的 `docker-build.sh`](https://github.com/whtthd/nestjs-template/blob/main/docker-build.sh)。

## Dockerfile 阶段约定

先构建 `install`。`format` 成功后运行 `lint`，这组检查与 `test` 并行执行。等待两组校验结束，全部通过才构建 `production`。阶段名称、依赖和可选的 `build`、`coverage-report` 见 [Dockerfile 约定](dockerfile-contract.md)。

按目标项目选择基础镜像、系统依赖、构建产物和启动方式。NestJS 可参考 [模板仓库的 `api.Dockerfile`](https://github.com/whtthd/nestjs-template/blob/main/api.Dockerfile)和 [`pm2.config.cjs`](https://github.com/whtthd/nestjs-template/blob/main/packages/api/pm2.config.cjs)。采用 PM2 的项目另读 [PM2 约定](pm2-contract.md)。

## `.dockerignore` 约定

`.dockerignore` 使用同目录 `dockerignore.md` 的模板，覆盖不同后台项目常见的本地配置、缓存、文档、agent/AI 工作目录和构建无关文件。私有化项目的测试与构建需要 `env/` 或 `src/env/` 时，模板默认允许这些目录进入构建上下文。

注意：

- `install` 阶段执行 `COPY . .` 后，`format`、`lint`、`test` 和 `build` 可以复用环境目录，不需要为每个 target 重复复制。
- `production` 优先从干净的 runtime / base 阶段开始，只复制生产依赖、编译产物和启动配置，不复制整个 build 工作目录；最终镜像不得保留 `/app/env` 或 `/app/src/env`。
- Prisma Client 在 Docker build 内生成并随源码编译时，排除宿主机的生成目录，例如 `src/library/prisma/generate/`；不要因此排除 `prisma/` schema 或 migration。
- 如果现有 Dockerfile 必须继承 build 阶段或整体复制工作目录，在最终阶段显式移除环境目录，并验证最终镜像；优先改成干净阶段和选择性复制。
- 干净 CI checkout 中不存在被 Git 忽略的环境文件时，构建流程必须在 `docker build` 前准备这些文件。
- `.dockerignore` 和 `.gitignore` 是两类文件，不要混成一份规则。

## `package.json` 脚本约定

如果项目保留 `package.json` 脚本，`deploy:docker` 应指向统一入口。平台参数按项目现有 Dockerfile 命名决定，例如：

```json
{
  "deploy:docker": "bash ./docker-build.sh -p <platform>"
}
```

`<platform>` 必须替换为项目实际 Dockerfile 的平台前缀，例如 `x86-debian.Dockerfile` 对应 `x86-debian`。不要在文档、CI 或脚本中分散维护多套正式 `docker build` 命令。

## 验证

1. 核对构建脚本选中的 Dockerfile、各 target 实际调用的命令，以及 `deploy:docker` 指向的入口。
2. 运行 `bash -n docker-build.sh`，检查脚本 diff 是否符合本次修改范围。
3. 按项目条件运行 Docker 构建，确认校验通过后才构建生产镜像，并核对生产产物、启动命令和环境文件。无法运行时记录原因。

## 模板文件

构建命令模板见同目录 `commands.md`，`package.json` 脚本模板见 `package.md`，`.dockerignore` 模板见 `dockerignore.md`，Dockerfile 接口见 `dockerfile-contract.md`，PM2 接口见 `pm2-contract.md`，镜像 tag 模板见 `tag.md`。NestJS 的配置示例见上方的 Dockerfile 阶段约定。
