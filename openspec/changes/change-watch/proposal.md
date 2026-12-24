# Change: F06 公告变更追踪

## Why

路书 / 强装 / 报名信息会改；P-1 F06 要回答「变了什么、跟我有没有关系」。跑者现在要重读整篇公告，容易漏。

## What Changes

- 新增 `change-watch` 能力：本地公告快照版本化；相邻版本字段级 diff；按我的赛季过滤；已读 / 未读计数。
- 只读本地 mock announcements；不抓微信 / 外网。

## Capabilities

### New Capabilities

- `change-watch`: 公告版本快照、字段级 diff、只报与我有关、已读

### Modified Capabilities

（无）

## Impact

- 接口：`GET /api/changes`、`POST /api/changes/{id}/ack`、`GET /api/changes/summary`
- 依赖 `season-calendar`；公告来自 race-api（8101）；表 `change_ack`
