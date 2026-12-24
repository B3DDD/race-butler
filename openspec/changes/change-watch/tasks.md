# Tasks

## 1. 快照

- [ ] 1.1 建 `announcement_snapshot` 表并写 `sync_snapshots(race_id)`（从 race-api 读 version 列表，幂等写入）；验证：两次 sync 后行数不变
- [ ] 1.2 对公告字段做 JSON 打印/读取；验证：fixture 的 v1/v2 字段能读回

## 2. diff 与过滤

- [ ] 2.1 实现相邻版本字段级 diff（嵌套用 a.b），kind 为 added/modified/removed；验证：entry_close 修改的测试
- [ ] 2.2 实现稳定 change id 与「只与我有关」过滤（season_race）；验证：无关 race 不出现的测试
- [ ] 2.3 `GET /api/races/{id}/announcements`（若 race-api 未露则补 BFF 端点）；验证：返回 v1/v2

## 3. ack 与 summary

- [ ] 3.1 `change_ack` 表与 POST ack（幂等、仅本人）；验证：两次 ack 不重复
- [ ] 3.2 `GET /api/changes/summary` unread；验证：ack 后 unread 减少
- [ ] 3.3 `GET /api/changes` 列表排序/字段；验证：pytest

## 4. 文档与验证

- [ ] 4.1 更新 `docs/API-contract.md`（changes 相关）；验证：路径对照
- [ ] 4.2 `pytest -q tests/test_changes.py` 全绿
- [ ] 4.3 `openspec validate change-watch --strict`；完成后 archive
