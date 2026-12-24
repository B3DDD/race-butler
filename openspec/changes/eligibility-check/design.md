# Design: F05 资格与材料核查

## Context

- `race-profile` 提供 `profile` 与 `document`；本变更要求 document 有可选 `detail` JSON（证书的 distance / finish_date）。
- F02 的赛事卡带 `eligibility_rules`（结构见下）；数据为 mock 数据时标 `simulated:true`。
- 判定必须是确定性的 Python 函数。

## Goals / Non-Goals

- Goals：按规则逐条比对、三态、讲清缺什么、能给出证据。
- Non-Goals：最终资格解释权/申诉、医疗判断、年龄/户籍等无数据规则。

## Decisions

- **规则 schema**（最小）：
  ```json
  {
    "certificate": {"distance": "full", "count": 1, "within_months": 24},
    "medical": {"within_months": 6}
  }
  ```
  `certificate.distance` 可为 `full`/`half`；`count` 为不小于 1 的整数。
- **document.detail**：`{"distance": "full", "finish_date": "2026-08-01"}`；体检不需要 detail，只用 valid_until。
- **窗口**：以 today 为基准往回 `within_months` 个自然月（用 dateutil 或手写月份减法）；`finish_date >= cutoff` 视为在窗口内。
- **状态机**：任一 rule 为 false → `ineligible`；全部 true → `eligible`；任一 required 资料缺失或规则缺 → `unknown`（unknown 不与 ineligible 混）。
- **输出**：`{race_id, race_name, status, rules_checked:[{kind, passed, requirement, actual}], reasons[], evidence[]}`。
- **LLM**：不调用。

## Data Model

`profile` / `document` 来自 profile 变更；本变更只读。`document.detail_json TEXT`（nullable）。

## API

`GET /api/eligibility?race_id=` → 返回一个 race；不带 race_id 则返回当前用户赛季每场的结果列表。

## Risks / Trade-offs

- [规则缺] → unknown，并明确「没有规则，无法判断」。
- [日期算法边界] → 参数化测试含月末/闰年。
- [mock 规则可能过于简单] → 文档标为模拟规则，不作为真实赛事依据。

## Migration Plan

依赖 profile 变更的 document 表加 `detail_json` 列；没有旧数据迁移。

## Open Questions

无。
