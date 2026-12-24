# Change: F05 资格与材料核查

## Why

P-1 的铁律：「日期与资格是算出来的，不是聊出来的」。资格门槛（证书有效期、体检有效期）复杂且各场不同；跑者常反复翻规程。F05 要用规则把「够 / 不够 / 缺什么」说清楚。

## What Changes

- 新增 `eligibility-check` 能力：按赛事的结构化规则 + 档案/证书/体检，判定 status ∈ {eligible, ineligible, unknown}，带 missing、evidence、每项 passed。
- 规则来自 race 数据的 `eligibility_rules`（结构化、带来源）；没有规则或没有资料 → unknown，不猜。
- 不调用 LLM；需要 document 增加可选 `detail` JSON（distance、finish_date）。

## Capabilities

### New Capabilities

- `eligibility-check`: 资格规则判定与缺项说明

### Modified Capabilities

（无）

## Impact

- 接口：`GET /api/eligibility`；依赖 `race-profile` 的 document.detail、`season-calendar` 的赛事规则
- 无外部依赖
