# Design: F06 公告变更追踪

## Context

- 数据来源：race-api 的 announcements（version、published_at、fields、evidence）。
- F02 的 `season_race` 决定「与谁有关」。
- 用户需要看到 diff 与未读计数。

## Goals / Non-Goals

- Goals：快照、字段级 diff、按赛季过滤、ack。
- Non-Goals：抓取爬虫、自然语言摘要（可后续）、跨竞赛通用变更订阅。

## Decisions

- **快照表**：`announcement_snapshot(race_id, version, published_at, fields_json, evidence_json, PRIMARY KEY(race_id, version))`；首次读到某版本时写入，之后不再改。
- **diff**：对相邻版本的所有 top-level 字段做比较（可嵌套 JSON 展平为 `a.b`），生成 `kind`。
- **change id**：`sha1(f"{race_id}|{from_version}|{to_version}|{field_path}")` 前 12 位，保证稳定 & 可用于 ack。
- **ack 表**：`change_ack(user_id, change_id, acked_at, PRIMARY KEY(user_id, change_id))`。
- **与赛季关联**：`GET /api/changes` 只查 `season_race` 中 user 的 race；`?all=1` 不做过滤。
- **排序**：按 published_at 降序、race_id 升序。
- **摘要**：使用模板如「entry_close: 2027-01-01 → 2027-01-05」；不调 LLM。

## Data Model

```sql
CREATE TABLE announcement_snapshot (race_id TEXT, version INTEGER, published_at TEXT,
  fields_json TEXT, evidence_json TEXT, PRIMARY KEY (race_id, version));
CREATE TABLE change_ack (user_id TEXT, change_id TEXT, acked_at TEXT,
  PRIMARY KEY (user_id, change_id));
```

## API

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/races/{id}/announcements` | 版本列表 |
| GET | `/api/changes` | 我的赛季变更（`?all=1` 可选） |
| POST | `/api/changes/{id}/ack` | 标记已读 |
| GET | `/api/changes/summary` | `{"unread": N}` |

## Risks / Trade-offs

- [旧版本数据缺失] → 不计算跨版本 diff，返回 `evidence` 不足的提示；不猜。
- [字段值类型变化] → diff 用 JSON 序列化后比较，避免类型异常。
- [ack 状态丢失] → 持久化 SQLite。

## Migration Plan

新表；初始快照由 seed 导入（或首次 GET 从 race-api 拉取）。

## Open Questions

无。
