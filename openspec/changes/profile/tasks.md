# Tasks

## 1. 数据层与种子

- [x] 1.1 新建 `app/butler_api.py`（FastAPI 应用 + SQLite 连接 helper + `init_db()`）；验证：`python -c "from app.butler_api import app"` 成功，`GET /healthz` 返回 200
- [x] 1.2 实现 `profile` / `document` / `audit_log` 三张表与 `data/butler.db` 初始化；验证：`sqlite3 data/butler.db ".tables"` 含三张表
- [x] 1.3 seed 5 个 demo 用户（id 取自 `docs/P0-proposal.md` 的 5 个场景）并可重复执行；验证：连续跑两次 seed 不重复插入

## 2. 档案与文档 API

- [x] 2.1 实现 `GET/PUT /api/profile` + 字段校验（display_name、home_city 必填）；验证：tests 中最小档案 200、缺字段 400 且 `error.fields` 指名
- [x] 2.2 实现 `GET/POST/DELETE /api/documents` 与 type 枚举校验、可选 `detail` JSON（distance / finish_date）；验证：medical 创建 201，非法 type 400，带 detail 的证书能读回
- [x] 2.3 实现身份约束：缺 `X-Demo-User` → 401；访问他人的 document → 404；验证：两个用户交叉读写的测试通过
- [x] 2.4 统一错误体 `{"error":{"code","message","fields"}}`；验证：400/401/404 的响应结构测试

## 3. 确定性规则

- [x] 3.1 实现 `expiry_status(days_left)` 与 `?today=` 注入；验证：20 天→expiring_soon、-1 天→expired、31 天→valid 的参数化测试
- [x] 3.2 把 `expiry_status` / `days_left` 加进 GET documents 输出，不调用任何模型；验证：测试 monkeypatch 模型层为空仍通过

## 4. 导出、删除、审计

- [x] 4.1 实现 `GET /api/profile/export`；验证：响应含 profile、documents、exported_at 三个键
- [x] 4.2 实现 `DELETE /api/profile` 级联清 documents；验证：删除后 GET 404，documents 为空
- [x] 4.3 每次写/删写 `audit_log`；验证：删除 document 后 SQL 可查到 action="document.delete"
- [x] 4.4 更新 `docs/API-contract.md` 中与档案相关的接口与示例；验证：文档里的每个 endpoint 都有对应测试

## 5. 集成验证

- [x] 5.1 跑 `pytest -q tests/test_profile.py` 全绿；验证：输出附在 PR/提交说明
- [x] 5.2 `openspec validate profile --strict` 通过（实施时用 `openspec instructions apply --change profile`）
- [x] 5.3 把本次「赛期新增」说明补到 `PREEXISTING.md` 对应的 diff 清单（不写赛前已有部分）

## Workflow follow-up

- 4.4 的接口示例与测试对照见本变更 `design.md`「v1 示例与契约核对」。已核对冻结契约，无需修改字段或文件。
- 完成后：`openspec archive profile --yes`，把 `race-profile` 合并进 main spec。
- 更新 `docs/P1-SDD-plan.md` 的勾选状态。
