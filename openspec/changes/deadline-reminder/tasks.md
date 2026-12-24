# Tasks

## 1. 提醒生成

- [ ] 1.1 建 `reminder` 表 + `UNIQUE(task_id, offset)`；验证：重复插入不增行
- [ ] 1.2 实现 `ensure_reminders(user_id, today)`：offset {7,3,1,0}，跳过已完成与 today>due_date；验证：T-7 命中、过期不生成
- [ ] 1.3 幂等测试；验证：执行两次总数不增

## 2. 查询与确认

- [ ] 2.1 实现 `GET /api/reminders?from=&to=`（默认窗口）与 user 隔离；验证：两用户交叉不可见
- [ ] 2.2 实现 `POST /api/reminders/{id}/ack`；验证：acked_at 持久化、他人 404
- [ ] 2.3 已 ack 的记录仍有 acked_at；验证：查询测试

## 3. .ics

- [ ] 3.1 实现 `/api/calendar.ics`（Content-Type text/calendar；CRLF；UID；SUMMARY）；验证：pytest 断言 BEGIN:VCALENDAR、至少 1 个 VEVENT
- [ ] 3.2 转义与 UID 唯一性；验证：带逗号的标题/两任务 UID 不同的测试
- [ ] 3.3 不依赖外网/模型：模型不可用仍可用；验证：测试通过

## 4. 文档与验证

- [ ] 4.1 在 `docs/API-contract.md` 写清 3 个接口与 `.ics` 样例；验证：文档路径与实现一致
- [ ] 4.2 `pytest -q tests/test_reminders.py` 全绿
- [ ] 4.3 `openspec validate deadline-reminder --strict`；完成后 archive
