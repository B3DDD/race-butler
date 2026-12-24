## Purpose

把跑者赛季里的每一场赛事展开成「今天到完赛」的确定性时间线：下一步是什么、还有几天、做完了没有。所有日期来自赛事卡中的字段或规则偏移，不使用模型猜日期。

## ADDED Requirements

### Requirement: 由赛历生成时间线任务

当 user_id 的赛季新增一场赛事时，系统 SHALL 按确定性模板生成 plan_task：有 entry_open 则「报名开始」；有 entry_close 则「报名截止」；有 draw_date 则「抽签」；有 pickup_start 则「领物」；有 race_date 则「比赛日」与「赛前 1 周检查」。缺少日期的可选任务 MUST NOT 被生成。

#### Scenario: 新比赛生成任务

- **WHEN** user-1 加入一场含 entry_open、entry_close、race_date 的比赛
- **THEN** GET /api/timeline 能看到该 race 的至少 3 个 task，due_date 分别等于对应日期

#### Scenario: 缺少日期不编造

- **WHEN** 该比赛没有 draw_date
- **THEN** 不会生成任何含「抽签」的 task

### Requirement: 今天视图

系统 SHALL 提供 GET /api/timeline/today?window=7（window 为 1–30 天，默认 7）；它 MUST 只返回 due_date 在 [today, today+window] 的未完成任务，按 due_date 升序，并带 days_left、race_id、race_name、title、status。

#### Scenario: 7 天内要办的事

- **WHEN** today=2027-01-03，某 task due_date=2027-01-06
- **THEN** 它出现在 /api/timeline/today?window=7 中，days_left=3

#### Scenario: 超过窗口不显示

- **WHEN** 同一天请求 window=1
- **THEN** due_date 为 3 天后的 task 不出现

### Requirement: 任务完成状态

系统 SHALL 提供 POST /api/tasks/{id}/complete 与 POST /api/tasks/{id}/uncomplete，状态 MUST 持久化；只能改当前 user_id 的任务。

#### Scenario: 标记完成

- **WHEN** user-1 POST /api/tasks/42/complete
- **THEN** 该 task 的 status="done"、completed_at 非空；刷新后仍为 done

#### Scenario: 改别人的任务

- **WHEN** user-2 尝试 complete user-1 的 task
- **THEN** 返回 404

### Requirement: 幂等与时效

同一 user_id × race_id × kind MUST 只有一条 task；重复导入同一场赛事 MUST NOT 重复生成。today MUST 用 Asia/Shanghai 本地日期（测试可用 ?today= 注入）。

#### Scenario: 重复导入不重复

- **WHEN** 同一场 race 被导入两次
- **THEN** 该 race 的 task 数量不变

### Requirement: 不调用语言模型

任务生成、days_left 与状态迁移 MUST 是纯规则；无 LLM 调用。

#### Scenario: 无模型也通过

- **WHEN** 模型服务不可用
- **THEN** 时间线接口仍返回 200 与同样结果
