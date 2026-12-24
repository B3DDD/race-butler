# Design: F02 赛事卡与我的赛季赛历

## Context

- F01 引入了 `app/butler_api.py` 与 SQLite；本变更沿用同一 app 与 `data/butler.db`。
- 赛事与公告快照来自本地 mock `race-api`（8101，见 `docs/参赛方案-v3-提交包与缺口.md` §5）。
- 当前没有账号系统，user_id 来自 `X-Demo-User`。

## Goals / Non-Goals

- Goals：按用户赛季列表、批量导入、字段证据透传、同周冲突。
- Non-Goals：报名交易、实时抓取、真实赛事数据更新（mock）。

## Decisions

- **只存关系**：`race` 数据仍以 mock race-api 为准；SQLite 只存 `season_race(user_id, race_id, added_at)`。
- **导入原子性**：先校验所有 race_id 存在，任一不存在 → 400，不写任何一条。1–20 的上限避免批量过大。
- **冲突**：读取时按 `date.fromisoformat(race_date).isocalendar()[:2]` 分组；不落表，避免陈旧。
- **证据**：原样透传 race-api 的 `evidence` 对象（source / as_of / simulated）。
- **搜索**：`GET /api/races?q=&month=YYYY-MM&province=` 用子串匹配 + 月份过滤；结果最多 50 条。
- **id 规则**：mock race_id 用 `run-2026-hangzhou` 这类稳定字符串。

## Data Model

```sql
CREATE TABLE season_race (
  user_id TEXT NOT NULL,
  race_id TEXT NOT NULL,
  added_at TEXT NOT NULL,
  PRIMARY KEY (user_id, race_id)
);
```

## API

| Method | Path | 返回 |
|---|---|---|
| GET | `/api/races?q=&month=&province=` | 赛事卡摘要列表 |
| GET | `/api/races/{id}` | 完整赛事卡 + evidence |
| POST | `/api/season/races` | `{added, existing, conflicts}` |
| GET | `/api/season` | `{races, conflicts}` |

## Risks / Trade-offs

- [race-api 不可用] → 返回 503 与明确 message，不返回空列表冒充。
- [数据缺字段] → null + evidence；前端显示「无数据」。
- [时区] → 只用日期字符串比较，不做时刻转换。

## Migration Plan

新增表；无迁移。若改 schema 先开新 change。

## Open Questions

无。
