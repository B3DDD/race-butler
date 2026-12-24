# Design: F03 我的参赛时间线

## Context

- F02 的 `season_race` 是输入；F01 的日期/到期规则已存在。
- 用户可见的「今天」一律用 Asia/Shanghai 的日期；测试可注入 `?today=YYYY-MM-DD`。
- 赛事日期来自 `race-api`：`race_date`、`entry_open`、`entry_close`、`draw_date`、`pickup_start`（可为空）。

## Goals / Non-Goals

- Goals：确定性模板、幂等、窗口过滤、完成状态、按用户隔离。
- Non-Goals：提醒推送（F04）、变更追踪（F06）、训练计划。

## Decisions

- **任务模板**：`kind` 固定枚举：`entry_open`、`entry_close`、`draw`、`pickup`、`race_day`、`week_before`。
  - `entry_open` ← entry_open；
  - `entry_close` ← entry_close；
  - `draw` ← draw_date；
  - `pickup` ← pickup_start；
  - `race_day` ← race_date；
  - `week_before` ← race_date − 7 天。
  只有源日期非空才生成；不把 `TBD` 当日期。
- **去重**：`UNIQUE(user_id, race_id, kind)` + upsert，重复导入安全。
- **`days_left`**：`(due_date - today).days`，在读时计算，不存。
- **`today`**：查询参数只用于测试与演示；生产用 `zoneinfo` / `Asia/Shanghai` 的当天。
- **存储**：`plan_task(id INTEGER PK, user_id, race_id, kind, title, due_date, status DEFAULT ''pending'', completed_at, created_at)`。

## Data Model

```sql
CREATE TABLE plan_task (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id TEXT NOT NULL,
  race_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  title TEXT NOT NULL,
  due_date TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',
  completed_at TEXT,
  UNIQUE (user_id, race_id, kind)
);
```

## API

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/timeline` | 全部任务（可 ?race_id=） |
| GET | `/api/timeline/today?window=7` | [today, today+window] 未完成，升序 |
| POST | `/api/tasks/{id}/complete` | 设 done + completed_at |
| POST | `/api/tasks/{id}/uncomplete` | 设 pending、completed_at=null |

### v1 契约核对

以上四个方法和路径与 `docs/API-contract.md` 第 3 节一致。冻结文件保持原样。任务表额外保存导入时的 `race_name` 和 `created_at`，这样读取已有任务无需再次访问赛事服务。返回字段仍按契约选择，`days_left` 在读取时计算。

赛季关系与任务在同一事务保存，任何一步失败都会回滚。重复导入时按类型更新有来源的日期、赛事名和标题，保留任务 ID 与完成状态。旧赛季可用同一批 ID 补录任务。演示日期只影响日期查询，完成时间记录实际操作时刻。

在 README 的两个本地服务运行后，以下示例用苏州站验证今天视图。将最后两个请求中的 `$id` 设为查询返回的任务 ID。

```bash
base=http://127.0.0.1:8000/api
user='X-Demo-User: u01'
curl -sS -H "$user" -H 'Content-Type: application/json' \
  -d '{"race_ids":["run-2027-suzhou"]}' "$base/season/races"
curl -sS -H "$user" "$base/timeline?race_id=run-2027-suzhou&today=2027-03-06"
curl -sS -H "$user" "$base/timeline/today?today=2027-03-06&window=7"
curl -sS -X POST -H "$user" "$base/tasks/$id/complete"
curl -sS -X POST -H "$user" "$base/tasks/$id/uncomplete"
```

对应 `tests/test_timeline.py` 的 `test_import_populates_timeline`、`test_window_includes_both_boundaries`、`test_complete_and_uncomplete_persist` 与 `test_owner_only`。五用户实测见 `reports/smoke-timeline.txt`。

## Risks / Trade-offs

- [赛事数据改日期 → 旧 task 过期]：由 F06 或重新生成策略处理；本变更只在 race 数据刷新时按 (user,race,kind) 更新 due_date（后续可加）。
- [today 注入可被滥用]：只在本地 demo 用；生产忽略该参数。

## Migration Plan

新表；无迁移。

## Open Questions

无。
