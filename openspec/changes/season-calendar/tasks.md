# Tasks

## 1. race-api 客户端与赛季存储

- [x] 1.1 在 `app/` 新增 `race_client.py`（httpx 或 requests；base 来自 `RACE_API_URL`，默认 `http://127.0.0.1:8101`，超时 ≤5s）；验证：对 stub 返回 `race_id` 的 GET 成功
- [x] 1.2 新增 `season_race` 表（主键 user_id+race_id），提供 `ensure_schema()`；验证：`sqlite3 data/butler.db ".schema season_race"` 有定义
- [x] 1.3 `GET /api/races` 支持 q/month/province，`GET /api/races/{id}` 透传 evidence；验证：pytest 用 fixture 断言 evidence 三字段存在

## 2. 批量导入与赛季读取

- [x] 2.1 实现 `POST /api/season/races`：1–20 个 id、全量存在性校验、原子写入、重复幂等；验证：新增 9 场测试、未知 id 400 测试、重复导入不增加
- [x] 2.2 实现 `GET /api/season`：当前用户赛事按 race_date 升序 + 证据；验证：pytest 断言排序
- [x] 2.3 实现 ISO 周冲突分组；验证：3/13 与 3/14 两场同组、3/20 不冲突的两个测试

## 3. 错误与边界

- [x] 3.1 race-api 失败 → 503 + message；未知 race → 404；缺 X-Demo-User → 401；验证：三个错误路径 test
- [x] 3.2 缺失字段保持 null（不填写文本）；验证：fixture 缺 entry_close 的断言

## 4. 文档与集成

- [x] 4.1 更新 `docs/API-contract.md`（新增的 4 个接口）；验证：文档与实现的路径逐一对应
- [x] 4.2 用 seed 的 5 个 demo 用户手动 curl 一遍：user-1 导入 9 场并看到冲突；验证：把响应记录到 `reports/smoke-season.txt`（或测试快照）
- [x] 4.3 `openspec validate season-calendar --strict` 通过；完成实现后 `openspec archive season-calendar --yes`

## Workflow follow-up

- 4.1 已比对冻结契约第 2 节的四个接口，示例和测试映射见本变更 `design.md`「v1 接口核对」。契约文件保持原样。
- 归档后更新 `docs/P1-SDD-plan.md` 状态。
