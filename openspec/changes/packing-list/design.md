# Design: F07 装包 / 强装清单

## Context

- 赛事数据 `gear_required`（从 race-api）与 F06 的版本 diff 提供输入。
- 用户要对每个 item 维护自己的状态。

## Goals / Non-Goals

- Goals：四区清单、按 user 保存状态、变更标记、进度。
- Non-Goals：购买、推荐装备、库存。

## Decisions

- **清单来源**：直接读 race.gear_required（`id` 稳定，如 `headlamp`），不把 item 表硬编码；列表每次读取时构建。
- **状态表**：`packing_state(user_id, race_id, item_id, state, updated_at, PRIMARY KEY(user_id, race_id, item_id))`；无记录视为 `unset`（未填）。
- **变更标记**：对比当前 race 的 `gear_required` 与上一条 announcement 的 gear 字段（由 change-watch 的 diff 提供）；新增 → `new`，移除 → `removed`（不进入 total）。
- **进度**：只统计 required 且未 removed：`total`、`packed`、`to_buy`、`missing = total - packed - to_buy`（unset 也计入 missing）。
- **未知 zone**：拒绝或标 unknown（不进入统计），保证四区枚举。
- **无 gear**：返回 `{items: [], message: "该赛事的强装数据未录入"}`，200 不报错。

## Data Model

```sql
CREATE TABLE packing_state (
  user_id TEXT NOT NULL, race_id TEXT NOT NULL, item_id TEXT NOT NULL,
  state TEXT NOT NULL, updated_at TEXT NOT NULL,
  PRIMARY KEY (user_id, race_id, item_id)
);
```

## API

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/packing?race_id=` | 当前用户的清单 + summary |
| POST | `/api/packing/{item_id}/state` | 设置 state（owned / to_buy / packed） |
| GET | `/api/packing/summary?race_id=` | 可选，返回计数 |

## Risks / Trade-offs

- [gear 数据变化导致 item 消失] → removed 保留展示，不计进度。
- [多赛事] → 始终带 race_id；不跨赛事混算。

## Migration Plan

新表；无迁移。

## Open Questions

无。
