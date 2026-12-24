# race-profile Specification

## Purpose

跑赛管家用一个最小化的个人参赛档案，记住跑者的证书、体检有效期和紧急联系人，让资格核查与到期提醒可以复用同一份信息，而不是每场赛事重新填一遍。

## Requirements

### Requirement: 最小参赛档案

系统 SHALL 提供一个按 user_id 隔离的个人参赛档案，至少包含显示名与常住城市，并可选包含紧急联系人。档案 MUST NOT 把身份证号或体检原件作为必填字段。

#### Scenario: 新建最小档案

- **WHEN** user-1 通过 PUT /api/profile 提交 {"display_name":"小周","home_city":"上海"}
- **THEN** 系统返回 200，且之后 GET /api/profile 返回同样的 display_name 与 home_city

#### Scenario: 缺少必要字段

- **WHEN** PUT /api/profile 缺少 display_name
- **THEN** 系统返回 400，并在 error.fields 中指明 display_name

### Requirement: 证书与体检条目

系统 SHALL 允许每个用户保存若干 document 条目；类型 MUST 属于 {certificate, medical, insurance}，并且包含 issued_at 与 valid_until 两个日期字段。系统 MUST 只保存摘要字段，不要求上传原件。

#### Scenario: 添加体检有效期

- **WHEN** user-1 POST /api/documents {"type":"medical","issued_at":"2026-12-01","valid_until":"2027-06-01"}
- **THEN** 系统返回 201，并可在 GET /api/documents 中按 id 检索到该条目

#### Scenario: 非法类型

- **WHEN** POST /api/documents 的 type 为 "passport"
- **THEN** 系统返回 400，且不写入记录

### Requirement: 可选 detail 元数据

系统 SHALL 允许 document 带可选的 detail JSON 对象（如证书的 distance、finish_date）并原样读取；detail 缺失 MUST NOT 阻止创建。detail 的取值如何用于资格判定由 eligibility-check 决定。

#### Scenario: 带 detail 的证书

- **WHEN** POST /api/documents 带 detail {"distance":"full","finish_date":"2026-08-01"}
- **THEN** 返回 201，GET /api/documents 返回同一个 detail

### Requirement: 有效期状态计算

系统 SHALL 用确定性的日期规则计算每个 document 的 expiry_status：valid、expiring_soon（≤30 天）或 expired（valid_until 早于 today）。计算 MUST NOT 调用语言模型。

#### Scenario: 临近到期

- **WHEN** 某 document 的 valid_until 比 today 晚 20 天
- **THEN** GET /api/documents 对它返回 expiry_status="expiring_soon"

#### Scenario: 已过期

- **WHEN** valid_until 早于 today
- **THEN** expiry_status="expired"，且 days_left 为负数

### Requirement: 用户隔离与删除

系统 SHALL 只允许请求所属的 user_id 读取、修改、删除自己的档案与文档；缺少身份 MUST 返回 401。删除档案 SHALL 同时删除该用户的 document 与相关导出链接，并写 audit_log。

#### Scenario: 跨用户读取被拒绝

- **WHEN** user-2 请求 user-1 的 document id
- **THEN** 系统返回 404，且不返回该文档内容

#### Scenario: 删除后不可读

- **WHEN** user-1 调用 DELETE /api/profile 后再 GET /api/profile
- **THEN** 系统返回 404，且其 document 不再可见

### Requirement: 导出与审计

系统 SHALL 提供 GET /api/profile/export，返回该用户档案与文档的 JSON 快照；每次创建、修改、删除 MUST 写一条 audit_log（user_id、action、target、at）。

#### Scenario: 导出自己的档案

- **WHEN** user-1 请求 GET /api/profile/export
- **THEN** 响应包含 profile、documents 与 exported_at 三个字段

#### Scenario: 删除写审计

- **WHEN** user-1 删除一条 document
- **THEN** audit_log 新增一条 action="document.delete" 的记录
