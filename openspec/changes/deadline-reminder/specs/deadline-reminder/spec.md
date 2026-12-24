## Purpose

把「截止日前该做的事」转成必然出现且不会重复的站内提醒，并让用户能把同一批事项导入自己的日历。提醒时间由日期规则算出，不调用模型，也不依赖外部推送服务。

## ADDED Requirements

### Requirement: 提醒计划生成

对每个未完成的 plan_task，系统 SHALL 在 due_date 的 T-7、T-3、T-1、当天（offset ∈ {7,3,1,0}）生成 reminder；scheduled_for MUST 为日期；同一 task × offset MUST 唯一；已过期（today > due_date）的 task MUST 不生成。

#### Scenario: T-7 提醒存在

- **WHEN** task due_date=2027-01-10，today=2027-01-03
- **THEN** GET /api/reminders 能看到该 task 的 offset=7、scheduled_for=2027-01-03 的 reminder

#### Scenario: 幂等

- **WHEN** 同一请求重复执行计划生成 2 次
- **THEN** reminder 总数不增加

### Requirement: 提醒查询

GET /api/reminders?from=&to= SHALL 返回当前 user_id 在窗口内的提醒，按 scheduled_for 升序；每条含 id、task_id、race_name、title、due_date、scheduled_for、offset、acked_at（可为 null）。

#### Scenario: 只看到自己的提醒

- **WHEN** user-1 与 user-2 都有提醒，user-1 请求
- **THEN** 只返回 user-1 的 reminder

### Requirement: 提醒确认

POST /api/reminders/{id}/ack SHALL 设置 acked_at；ack 过的 reminder 仍可查询但 MUST 带 acked_at。仅本人可操作。

#### Scenario: 确认提醒

- **WHEN** user-1 POST /api/reminders/7/ack
- **THEN** 再 GET 时 reminder 7 的 acked_at 非空

### Requirement: 导出 .ics

系统 SHALL 提供 GET /api/calendar.ics（当前 user_id），返回合法 VCALENDAR（含 VEVENT：UID、DTSTART;VALUE=DATE、SUMMARY、DESCRIPTION），每个未完成任务至少 1 条，且不依赖外网。

#### Scenario: 导出合法日历

- **WHEN** user-1 GET /api/calendar.ics
- **THEN** Content-Type 为 text/calendar，正文以 BEGIN:VCALENDAR 开头、含至少 1 个 VEVENT 与 END:VCALENDAR

### Requirement: 无外部推送依赖

系统 MUST NOT 调用短信 / 邮件 / 微信 / 推送 API；提醒只在本地返回并可由 .ics 导入。

#### Scenario: 离线也能生成

- **WHEN** 环境无外网、模型也不可用
- **THEN** /api/reminders 与 /api/calendar.ics 正常返回
