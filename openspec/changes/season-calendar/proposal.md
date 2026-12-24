# Change: F02 赛事卡与我的赛季赛历

## Why

「赛季多赛发烧友」一季要管 8–10 场，信息散在多个公众号 / App。P-1 的 F02 要一张可核验的赛事卡、一张只属于自己的赛季赛历，并支持一次导入、标出同周末冲突。

## What Changes

- 新增 `season-calendar` 能力：读本地 `race-api` 的赛事卡，允许一次把 1–20 场加入「我的赛季」。
- 赛事卡每个字段带 `evidence`（`source`、`as_of`）；缺字段为 null，不编造。
- 同 ISO 周内多于 1 场 → `conflicts` 分组。
- 导入幂等；不存在的 race_id → 400 + `missing` 列表。

## Capabilities

### New Capabilities

- `season-calendar`: 可核验赛事卡、我的赛季、批量导入、同周末冲突

### Modified Capabilities

（无）

## Impact

- 新增接口：`GET /api/races`、`GET /api/races/{id}`、`POST /api/season/races`、`GET /api/season`
- 数据表：`season_race(user_id, race_id, added_at)`
- 依赖：本地 mock `race-api`（8101）、FastAPI、SQLite
