# Change: F07 装包 / 强装清单

## Why

P-1 F07：赛事 + 组别 → 「身上 / 包里 / 存包 / 换装点」四区清单。强装会改，漏一件可能影响资格；要在离线环境里生成、勾选、看到变化。

## What Changes

- 新增 `packing-list` 能力：按赛事 `gear_required`（含 zone）生成四区清单。
- 状态 owned / to_buy / packed 持久化；进度汇总。
- 强装清单变更 → 标 `new` / `removed` 并提示。

## Capabilities

### New Capabilities

- `packing-list`: 四区强装清单、状态、变更标记、进度

### Modified Capabilities

（无）

## Impact

- 接口 `/api/packing`、`/api/packing/{item_id}/state`
- 表 `packing_state`；依赖 change-watch 与 race 的 gear 数据
