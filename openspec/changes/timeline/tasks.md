# Tasks

## 1. 任务生成器

- [x] 1.1 建 `plan_task` 表与 `UNIQUE(user_id, race_id, kind)`；验证：重复 upsert 后行数不增
- [x] 1.2 实现 `generate_tasks(user_id, race)`：6 个 kind 的有数据才生成；验证：含/缺 draw_date 的两个 fixture 测试
- [x] 1.3 在 `POST /api/season/races` 成功后调用生成器；验证：导入一场后 GET /api/timeline 非空

## 2. 查询与完成

- [x] 2.1 实现 `GET /api/timeline` 与 `GET /api/timeline/today?window=`（1–30、默认 7）、`days_left` 计算；验证：window=1 隐藏 3 天后任务的测试
- [x] 2.2 实现 complete / uncomplete；验证：状态与 completed_at 持久化的测试
- [x] 2.3 仅本人可改（越权 404）；验证：user-2 操作 user-1 task 的测试
- [x] 2.4 `?today=` 注入；验证：固定 today 的断言

## 3. 边界

- [x] 3.1 窗口参数非法（0/31/abc）→ 400；验证：3 个参数化测试
- [x] 3.2 同一 race 重复导入不重复生成；验证：任务数不变

## 4. 文档与验证

- [x] 4.1 更新 `docs/API-contract.md`（timeline / complete）；验证：路径对照
- [x] 4.2 `pytest -q tests/test_timeline.py` 全绿；把命令输出记入提交说明
- [ ] 4.3 `openspec validate timeline --strict`；完成后 `openspec archive timeline --yes`

4.1 已按冻结契约第 3 节核对四个接口。调用示例和测试对照记录在本变更 `design.md` 中，契约文件未修改。
