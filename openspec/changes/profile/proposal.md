# Change: F01 个人参赛档案

## Why

P-1 的 ICP（赛季多赛发烧友）一个赛季要管 8–10 场；成绩证书、体检有效期、紧急联系人反复复用。F01 是 P-1 的 P0 第一件，没有档案，F05 资格核查和 F04 到期提醒就没有输入。

## What Changes

- 新增 `race-profile` 能力：按 `user_id` 隔离的最小参赛档案。
- 档案字段：显示名、常住城市、紧急联系人（可选）；证书/体检/保险条目：类型、签发日、有效期。
- 到期计算：T-30 / T-7 / T-1 / 已过期（确定性日期）。
- 个人数据导出、删除；写 `audit_log`。
- 仅用合成数据与 demo 用户；不存证件原图、体检原件；不接外部 API。

## Capabilities

### New Capabilities

- `race-profile`: 个人参赛档案、证书/体检有效期、最小字段、导出与删除

### Modified Capabilities

（无）

## Impact

- 新增接口：`GET/PUT /api/profile`、`GET/POST/DELETE /api/documents`、`GET /api/profile/export`
- 新增数据表：`profile`、`document`、`audit_log`
- 依赖：Python 标准库 `sqlite3`、现有 FastAPI；不引入外部服务
- 不做：健康判断、上传原件、真实身份认证（用 demo 用户）
