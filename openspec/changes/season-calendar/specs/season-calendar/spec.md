## Purpose

跑赛管家把公开赛事快照转成带来源的赛事卡，并让跑者把整个赛季 6–10 场一次加入自己的赛历；同一 ISO 周里出现多场时要报出冲突，而没有依据的字段必须留空。

## ADDED Requirements

### Requirement: 可核验的赛事卡

系统 SHALL 从本地 race-api 读取赛事卡并以 JSON 返回；卡片 MUST 至少含 race_id、name、race_date、city、province、distance、grade、entry_open、entry_close。来自 mock 的字段 MUST 带 evidence（source、as_of、simulated）。

#### Scenario: 取得一场赛事

- **WHEN** 客户端 GET /api/races/run-2026-hangzhou
- **THEN** 响应含 name、race_date、city、province 与 evidence.source、evidence.as_of

### Requirement: 我的赛季批量导入

系统 SHALL 接受 POST /api/season/races 的 {"race_ids": [...]}（1–20 个）并把它们加入当前 user_id 的赛季；重复 race_id MUST 幂等不重复；不存在的 race_id MUST 返回 400 并在 error.missing 列出。

#### Scenario: 一次导入 9 场

- **WHEN** user-1 POST 9 个存在的 race_id
- **THEN** GET /api/season 返回 9 场且按 race_date 升序

#### Scenario: 含未知赛事

- **WHEN** race_ids 含 "not-a-race"
- **THEN** 返回 400，error.missing 含 "not-a-race"，且这一批都不写入

### Requirement: 同周末冲突

系统 SHALL 按 race_date 所在的 ISO 周（周一至周日）分组；同组内 >1 场时 MUST 在 GET /api/season 的 conflicts 中给出 race_id 列表。

#### Scenario: 同周末两场

- **WHEN** user-1 的赛季含 2027-03-14 与 2027-03-13 两场
- **THEN** GET /api/season 的 conflicts 含这两个 race_id 的分组

### Requirement: 只返回有依据的值

系统 MUST NOT 为缺失字段填猜测值；缺失字段为 null 并保留 evidence 字段。模拟数据 MUST 带 simulated=true。

#### Scenario: 缺失报名截止

- **WHEN** 某 race 的 entry_close 在数据中缺失
- **THEN** JSON 中 entry_close 为 null，且不是 "待定" 之类的文本
