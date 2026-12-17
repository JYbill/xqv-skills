# 成员与权限

先读[模板约定](http-api.md#扩展模板约定)。先按名称和邮箱确认唯一目标。角色绑定 ID 与用户或角色 ID 不通用。授予角色要核对两端 ID，撤销绑定用绑定自身的 ID。创建密钥、获取重置令牌时只交付到已授权的安全位置。密钥可能仅显示一次。当前用户专属操作可能需要用户身份。

## 查询

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 权限检查 | `curl -q "${auth[@]}" "$base/api/v1/authz/check" --json @- <<< "${payload:?}"` | 数组元素 relation, object |
| 当前组织 | `curl -q "${auth[@]}" "$base/api/v2/orgs/me"` | — |
| 组织偏好 | `curl -q "${auth[@]}" "$base/api/v1/org/preferences"` | — |
| 组织偏好 | `curl -q "${auth[@]}" "$base/api/v1/org/preferences/${name:?}"` | — |
| 用户偏好 | `curl -q "${auth[@]}" "$base/api/v1/user/preferences"` | — |
| 用户偏好 | `curl -q "${auth[@]}" "$base/api/v1/user/preferences/${name:?}"` | — |
| 用户列表 | `curl -q "${auth[@]}" "$base/api/v2/users"` | — |
| 用户详情 | `curl -q "${auth[@]}" "$base/api/v2/users/${id:?}"` | — |
| 重置令牌 | `curl -q "${auth[@]}" "$base/api/v2/users/${id:?}/reset_password_tokens" --no-clobber -o "${output:?}"` | 受控文件 |
| 用户角色 | `curl -q "${auth[@]}" "$base/api/v2/users/${id:?}/roles"` | — |
| 用户角色绑定 | `curl -q "${auth[@]}" "$base/api/v2/user_roles/${id:?}"` | — |
| 角色列表 | `curl -q "${auth[@]}" "$base/api/v1/roles"` | — |
| 角色详情 | `curl -q "${auth[@]}" "$base/api/v1/roles/${id:?}"` | — |
| 角色成员 | `curl -q "${auth[@]}" "$base/api/v2/roles/${id:?}/users"` | — |
| 当前服务账号 | `curl -q "${auth[@]}" "$base/api/v1/service_accounts/me"` | — |
| 服务账号列表 | `curl -q "${auth[@]}" "$base/api/v1/service_accounts" --url-query "limit=20"` | 可选 query, sort, order, offset |
| 服务账号详情 | `curl -q "${auth[@]}" "$base/api/v1/service_accounts/${id:?}"` | — |
| 服务账号密钥 | `curl -q "${auth[@]}" "$base/api/v1/service_accounts/${id:?}/keys"` | — |
| 服务账号角色 | `curl -q "${auth[@]}" "$base/api/v1/service_accounts/${id:?}/roles"` | — |
| 服务账号角色绑定 | `curl -q "${auth[@]}" "$base/api/v1/service_account_roles/${id:?}"` | — |
| 认证域列表 | `curl -q "${auth[@]}" "$base/api/v2/auth_domains"` | — |
| 认证域详情 | `curl -q "${auth[@]}" "$base/api/v2/auth_domains/${id:?}"` | — |

## 修改与外部操作

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 更新当前组织 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/orgs/me" --json @- <<< "${payload:?}"` | 必填 id |
| 更新组织偏好 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/org/preferences/${name:?}" --json @- <<< "${payload:?}"` | 字段 value |
| 更新用户偏好 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/user/preferences/${name:?}" --json @- <<< "${payload:?}"` | 字段 value |
| 创建用户 | `curl -q "${auth[@]}" "$base/api/v2/users" --json @- <<< "${payload:?}"` | 必填 email |
| 更新用户 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/users/${id:?}" --json @- <<< "${payload:?}"` | 必填 displayName |
| 生成重置令牌 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/users/${id:?}/reset_password_tokens" --no-clobber -o "${output:?}"` | 受控文件 |
| 创建用户角色绑定 | `curl -q "${auth[@]}" "$base/api/v2/user_roles" --json @- <<< "${payload:?}"` | 必填 userId, roleId |
| 创建角色 | `curl -q "${auth[@]}" "$base/api/v1/roles" --json @- <<< "${payload:?}"` | 必填 name |
| 更新角色 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/roles/${id:?}" --json @- <<< "${payload:?}"` | 必填 description, transactionGroups |
| 更新当前服务账号 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/service_accounts/me" --json @- <<< "${payload:?}"` | 必填 name |
| 创建服务账号 | `curl -q "${auth[@]}" "$base/api/v1/service_accounts" --json @- <<< "${payload:?}"` | 必填 name |
| 更新服务账号 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/service_accounts/${id:?}" --json @- <<< "${payload:?}"` | 必填 name |
| 创建服务账号密钥 | `curl -q "${auth[@]}" "$base/api/v1/service_accounts/${id:?}/keys" --json @- <<< "${payload:?}" --no-clobber -o "${output:?}"` | 必填 name, expiresAt。受控文件 |
| 更新服务账号密钥 | `curl -q "${auth[@]}" -X PUT "$base/api/v1/service_accounts/${id:?}/keys/${key_id:?}" --json @- <<< "${payload:?}"` | 必填 name, expiresAt |
| 创建服务账号角色绑定 | `curl -q "${auth[@]}" "$base/api/v1/service_account_roles" --json @- <<< "${payload:?}"` | 必填 serviceAccountId, roleId |
| 创建认证域 | `curl -q "${auth[@]}" "$base/api/v2/auth_domains" --json @- <<< "${payload:?}"` | 必填 name, config |
| 更新认证域 | `curl -q "${auth[@]}" -X PUT "$base/api/v2/auth_domains/${id:?}" --json @- <<< "${payload:?}"` | 必填 config |

## 删除与撤销

| 操作 | 单次请求 | 参数提示 |
| --- | --- | --- |
| 删除用户 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/users/${id:?}"` | — |
| 删除用户角色绑定 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/user_roles/${id:?}"` | — |
| 删除角色 | `curl -q "${auth[@]}" -X DELETE "$base/api/v1/roles/${id:?}"` | — |
| 删除服务账号 | `curl -q "${auth[@]}" -X DELETE "$base/api/v1/service_accounts/${id:?}"` | — |
| 撤销密钥 | `curl -q "${auth[@]}" -X DELETE "$base/api/v1/service_accounts/${id:?}/keys/${key_id:?}"` | — |
| 删除服务账号角色绑定 | `curl -q "${auth[@]}" -X DELETE "$base/api/v1/service_account_roles/${id:?}"` | — |
| 删除认证域 | `curl -q "${auth[@]}" -X DELETE "$base/api/v2/auth_domains/${id:?}"` | — |

## 创建服务账号并单独授权

先查重。只创建账号时执行第一条请求即可。授予角色前，核对新账号 ID、角色 ID 和权限范围。创建密钥是另一项操作。

```bash
payload='{"name":"observability-reader"}'
curl -q "${auth[@]}" "$base/api/v1/service_accounts" --json @- <<< "${payload:?}"
```

```bash
payload='{"serviceAccountId":"SERVICE_ACCOUNT_ID","roleId":"ROLE_ID"}'
curl -q "${auth[@]}" "$base/api/v1/service_account_roles" --json @- <<< "${payload:?}"
```

## 请求体索引

| 方法与路径 | OpenAPI 类型 |
| --- | --- |
| `POST /api/v1/authz/check` | `AuthtypesTransaction[]` |
| `PUT /api/v2/orgs/me` | `TypesOrganization` |
| `PUT /api/v1/org/preferences/{name}` | `PreferencetypesUpdatablePreference` |
| `PUT /api/v1/user/preferences/{name}` | `PreferencetypesUpdatablePreference` |
| `POST /api/v2/users` | `AuthtypesPostableUser` |
| `PUT /api/v2/users/{id}` | `TypesUpdatableUser` |
| `POST /api/v2/user_roles` | `AuthtypesPostableUserRole` |
| `POST /api/v1/roles` | `AuthtypesPostableRole` |
| `PUT /api/v1/roles/{id}` | `AuthtypesUpdatableRole` |
| `PUT /api/v1/service_accounts/me` | `ServiceaccounttypesPostableServiceAccount` |
| `POST /api/v1/service_accounts` | `ServiceaccounttypesPostableServiceAccount` |
| `PUT /api/v1/service_accounts/{id}` | `ServiceaccounttypesPostableServiceAccount` |
| `POST /api/v1/service_accounts/{id}/keys` | `ServiceaccounttypesPostableFactorAPIKey` |
| `PUT /api/v1/service_accounts/{id}/keys/{fid}` | `ServiceaccounttypesUpdatableFactorAPIKey` |
| `POST /api/v1/service_account_roles` | `ServiceaccounttypesPostableServiceAccountRole` |
| `POST /api/v2/auth_domains` | `AuthtypesPostableAuthDomain` |
| `PUT /api/v2/auth_domains/{id}` | `AuthtypesUpdatableAuthDomain` |
