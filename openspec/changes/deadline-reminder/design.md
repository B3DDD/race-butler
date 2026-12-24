# Design: F04 截止日提醒

## Context

- F03 的 plan_task 是唯一来源；日期以 `YYYY-MM-DD` 存。
- 离线环境：没有短信 / 邮件 / 微信通道。
- 用户需要「今天必须知道」的提醒和可导入手机日历的 `.ics`。

## Goals / Non-Goals

- Goals：T-7/T-3/T-1/当天提醒、幂等、确认、.ics 导出。
- Non-Goals：真实推送、订阅、跨时区。

## Decisions

- **reminder 表**：`id, user_id, task_id, offset, scheduled_for, created_at, acked_at`；`UNIQUE(task_id, offset)`。
- **生成时机**：读取提醒时按需 `ensure_reminders(user_id, today)`，纯函数、幂等；无需后台进程。
- **窗口**：`GET /api/reminders` 默认 [today−7, today+30]；显式 from/to 优先；按 scheduled_for 升序。
- **.ics**：标准 VEVENT，全日期；UID 由 `race_id-kind-offset@race-butler.local` 派生；行分隔用 CRLF；文本转义 `, ; \`。
- **无推送**：前端「今日三件事」+ .ics 下载即可。

## Data Model

```sql
CREATE TABLE reminder (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id TEXT NOT NULL, task_id INTEGER NOT NULL, offset INTEGER NOT NULL,
  scheduled_for TEXT NOT NULL, created_at TEXT NOT NULL, acked_at TEXT,
  UNIQUE(task_id, offset)
);
```

## API

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/reminders?from=&to=` | 当前 user 的提醒 |
| POST | `/api/reminders/{id}/ack` | 设置 acked_at |
| GET | `/api/calendar.ics` | 导出当前 user 的日历 |

## Risks / Trade-offs

- [重复提醒/旧数据] → UNIQUE + 读取时 upsert；旧 task 完成则不再生成新提醒。
- [.ics 被手机拒绝] → 做 RFC 5545 基本校验；测试断言 BEGIN/END、UID 唯一。

## Migration Plan

新表；无迁移。

## Open Questions

无。
