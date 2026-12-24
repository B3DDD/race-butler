# Change: F03 我的参赛时间线

## Why

F02 只解决「我报了哪几场」。P-1 的 F03 要把每场从今天到完赛的下一步摊开：今天要做什么、还剩几天。P-1 的成功标准直接取决于「硬节点不漏」。

## What Changes

- 新增 `race-timeline` 能力：从赛季与赛事日期生成 `plan_task` 与「今天」视图。
- 规则模板：报名开始 / 截止、抽签、领物、比赛日、赛前 1 周检查；只用有数据的日期，缺数据不编。
- 接口：`GET /api/timeline`、`GET /api/timeline/today?window=7`、`POST /api/tasks/{id}/complete`。
- 生成幂等；完成状态持久化。

## Capabilities

### New Capabilities

- `race-timeline`: 从赛历生成确定性时间线，「今天」视图与任务完成状态

### Modified Capabilities

（无）

## Impact

- `plan_task` 表；`GET /api/timeline`、`GET /api/timeline/today`、`POST /api/tasks/{id}/complete`
- 依赖 `season-calendar` 与 `race-api`；无模型调用
