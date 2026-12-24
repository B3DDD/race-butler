## Purpose

把赛事规则与跑者自己的证书、体检有效期做确定性比对，给出「够 / 不够 / 缺什么」的答案；它不替用户拍板能否参赛，不确定时明确说「不确定」。

## ADDED Requirements

### Requirement: 结构化资格规则

系统 SHALL 从赛事快照读取结构化 eligibility_rules（例如 certificate: distance / count / within_months；medical: within_months），每个规则有 source 与 as_of。缺少 eligibility_rules 的赛事 MUST 返回 status="unknown"，不得默认合格。

#### Scenario: 赛事有规则

- **WHEN** GET /api/eligibility 对某赛事
- **THEN** 响应含该赛事的 status 与 rules_checked

### Requirement: 三种状态

系统 SHALL 返回 status ∈ {eligible, ineligible, unknown}。仅当全部规则通过时是 eligible；任一规则不通过是 ineligible；缺少参赛资料或规则时是 unknown。每个 ineligible 或 unknown MUST 给出 reasons。

#### Scenario: 满足全马证书要求

- **WHEN** 规则要求 24 个月内 1 次全马，document.detail 有 distance="full"、finish_date 在窗口内
- **THEN** 该规则 passed=true

#### Scenario: 缺体检资料

- **WHEN** 规则要求体检有效期 6 个月内，但用户没有 medical 文档
- **THEN** status="unknown"，reasons 含「缺少体检有效期」

### Requirement: 按有效期计算

证书的 finish_date 与体检的 valid_until SHALL 按 today − within_months 计算窗口；过期 MUST 判不通过（ineligible），并显示 days_left。

#### Scenario: 体检过期

- **WHEN** valid_until 早于 today
- **THEN** status="ineligible"，reason 指出体检已过期

### Requirement: 规则可解释

GET /api/eligibility SHALL 返回每个检查项的 passed、requirement、actual、evidence。系统 MUST NOT 调用语言模型来决定最终 status。

#### Scenario: 不调用模型

- **WHEN** 模型服务不可用
- **THEN** /api/eligibility 仍返回 200 与同样的判定
