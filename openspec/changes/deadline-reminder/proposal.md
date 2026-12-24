# Change: F04 截止日提醒

## Why

P-1 的成功标准是「0 次错过影响参赛资格的时间节点」。用户不能只靠短信；赛期离线，需要站内提醒 + 可导入日历的 `.ics`。

## What Changes

- 新增 `deadline-reminder` 能力：根据 plan_task.due_date 生成 T-7 / T-3 / T-1 / 当天的 reminder；提供查询、确认、`.ics` 下载。
- 不接邮件 / 短信 / 微信 / 推送；赛期完全离线。

## Capabilities

### New Capabilities

- `deadline-reminder`: 规则提醒、查询、确认、`.ics` 导出

### Modified Capabilities

（无）

## Impact

- 数据表 `reminder`；接口 `/api/reminders`、`/api/reminders/{id}/ack`、`/api/calendar.ics`
- 依赖 `timeline` 的 `plan_task`
