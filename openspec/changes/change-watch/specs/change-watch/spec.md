## Purpose

跑赛管家保留赛事公告与强装清单的版本快照，用确定性 diff 告诉跑者「这次变了哪几条、和我有没有关系」，而不是让他重读整篇公告；每条变更都要有原文与版本依据。

## ADDED Requirements

### Requirement: 版本快照

系统 SHALL 能从本地 race-api 取得某赛事的公告版本列表，每个版本含 version、published_at、fields（JSON）与 evidence。旧版本 MUST 保持可读，不可覆盖。

#### Scenario: 看到两个版本

- **WHEN** GET /api/races/run-2026-hangzhou/announcements
- **THEN** 返回至少 [v1, v2]，每个含 version 与 published_at

### Requirement: 字段级 diff

系统 SHALL 对相邻版本计算字段级 diff，返回 field_path、old_value、new_value、kind ∈ {added, modified, removed}。同一输入 MUST 产生同一 diff。

#### Scenario: 报名截止改了

- **WHEN** v1 entry_close=2027-01-01，v2 entry_close=2027-01-05
- **THEN** changes 有一条 field_path="entry_close"，old/new 对应，kind="modified"

### Requirement: 只报与我有关

GET /api/changes SHALL 默认只返回属于当前 user_id 的赛季的赛事变更；可带 ?all=1 查看全部。每条 MUST 含 race_id、race_name、published_at、evidence。

#### Scenario: 无关赛事不出现

- **WHEN** user-1 的赛季没有 race-X，race-X 有 v2 变更
- **THEN** user-1 的 /api/changes 不含 race-X

### Requirement: 已读与摘要

系统 SHALL 提供 POST /api/changes/{id}/ack 与 GET /api/changes/summary（unread 数）。ack MUST 持久化到当前 user_id，且幂等。

#### Scenario: 未读计数减少

- **WHEN** user-1 ack 一条 unread 变更前 unread=2、ack 后
- **THEN** unread=1

### Requirement: 离线、无 LLM 判定

diff 与「与我有关」过滤 MUST 为本地确定性计算，不调用外部 API；摘要文字可以由模板生成，MUST NOT 改变数值。

#### Scenario: 无外网仍可用

- **WHEN** 外网不可用
- **THEN** /api/changes 正常返回已存版本的 diff
