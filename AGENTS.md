# AGENTS.md — 交给 Codex 的入口（跑赛管家 / race-butler）

> 更新：2026-12-24 ｜ 这是接手实现的唯一入口。先读完本文件，再读它链接的 4 个文件。
> 所有回复 / 文档用中文；代码注释可以中英混排。

## 一句话

**跑赛管家**：给「**赛季多赛发烧友**」（一季 6–10 场、至少 2 场跨城）的**报名之后**个人参赛计划助手。
——「报名之后，交给我。」不卖名额、不做计时、不做训练处方。

## 现在在哪一步

| 阶段 | 状态 |
|---|---|
| P-1 战略 | 完成：`docs/P-1-跑赛管家/` |
| P0 定义 | 已签：`PROPOSAL.md`（用户 2026-12-24 批准） |
| P1 SDD | **已开始**：OpenSpec 2.3.0 已初始化；7 个 P0 change 的 proposal/specs/design/tasks 已通过 `openspec validate --strict`；**代码尚未实现** |
| 方向二 | **用户已决定要做**：见 `docs/方向二-推理优化-计划.md` |
| 旧代码 | `app/review.py` 等是旧「赛事信息质检 / 海关单」legacy —— **不要拿它当作品** |

## 必读（按顺序）

1. `PROPOSAL.md` — 7 个 P0 功能、边界、成功标准（已签）
2. `docs/参赛方案-v3-提交包与缺口.md` — 赛规、mock API、Dashboard、SGLang 部署、5 APP 改版
3. `docs/P1-SDD-plan.md` — 7 个 change、执行顺序、工程底座
4. `docs/API-contract.md` — 跨 change 的对外 API 契约（**别改**，要改先停下问用户）
5. `openspec/changes/<change>/` — 当前 change 的 `proposal.md` / `specs/**/spec.md` / `design.md` / `tasks.md`
6. 需要 P-1 背景时：`docs/P-1-跑赛管家/brief.md`、`docs/P-1-跑赛管家/05-功能与架构建议.md`

## 硬约束（违反 = 失格或扣分）

- **离线**：评审在断网机器上跑 `bash start.sh`。不得依赖任何外部 API（模型推理只能用自建 SGLang）；不得在运行时 `pip install`；不得引用 CDN 字体 / JS；所有 mock 数据本地。
- **资源**：队伍只有 **1 张可用 W7900D 48GB**（实例里另一张是 AMD 预置 Local Agent，不许碰）；100GB 内存、本地盘 ~300GB、持久盘 25GB。**只装一个模型**，不要同时载 35B 和 27B。
- **模型**：推荐 Qwen4-35B / DaisyRose-27B（量化单卡）；**方向二**必须 Qwen4-35B Q4（统一镜像自带、不得改权重），另交 `FROM <official>@sha256:<digest>` 的 Dockerfile。
- **5 个开发日**：1/11–1/15；1/15 24:00 提交截止并清空实例；1/16 离线检查；1/17 路演（5 分钟 + 3 分钟问答）。
- **评审只看赛期新增**：1/11 打 `contest-base` tag；赛前已有的都记在 `PREEXISTING.md`；赛期每个 commit 记进去。
- **安全 / 边界**：只用合成数据（`simulated:true`）；P-1 的「不做」清单不能扩：不做报名交易/计时/社区/电商/训练处方/实时导航/实时医疗。用户身份在比赛版用 `X-Demo-User` 是 demo，不是生产鉴权。
- **日期 / 资格是算出来的，不是聊出来的**：LLM 不做最终资格 / 截止日判断；规则是纯 Python 确定性函数，可被 pytest 断言。
- **不要**在赛前把实现做完再假装赛期新增；按 change 分步、有 commit、有测试。

## 怎么工作（P1 SDD，按 ai-dev-flow）

```bash
cd 27_SGLang黑客松
openspec list
openspec status --change profile
openspec instructions apply --change profile
# 按 openspec/changes/profile/tasks.md 逐项实现（把 [ ] 改 [x]）
pytest -q tests/test_profile.py
openspec validate profile --strict
openspec archive profile --yes
```

- **一次只做一个 change**（顺序见 `docs/P1-SDD-plan.md` §1：profile → season-calendar → timeline → deadline-reminder → eligibility-check → change-watch → packing-list）。
- 先把「工程底座」做起来（`docs/P1-SDD-plan.md` §3）：mock APIs、seed、BFF 基础、PWA、agent、start.sh、Dashboard。
- **越界必须停**：改 `PROPOSAL.md` 范围 / 成功标准 / `docs/API-contract.md` 的对外字段 / 引入新第三方依赖 / 删增 feature —— 停下问用户。
- 实现细节（文件、函数、命名、测试结构）你可自定。
- 每个任务都带「验证：…」——没跑测试/命令不算完成。每步后 `git add && git commit`（小而清楚的 commit）。
- 实现完一个 change：在 `tasks.md` 打勾 → `openspec validate --strict` → `openspec archive <name> --yes` → 更新 `docs/P1-SDD-plan.md` 状态与 commit sha → 在 `PREEXISTING.md` 的「赛期新增」加一行。
- **不知道就记 open question / 问人**，不要编造数据或数字。

## 建议的第一条指令（给 Codex）

> 先读 `AGENTS.md` 与其「必读」4 个文件；确认当前 `openspec list`。从 change `profile` 开始：读 `openspec instructions apply --change profile` 与 `openspec/changes/profile/{proposal,design,tasks}.md`，按 tasks 实现，跑 `pytest` 与 `openspec validate profile --strict`，完成后 archive 并在 `docs/P1-SDD-plan.md` 记录 commit sha。不要碰 `docs/API-contract.md` 的字段；如必要先问。

## 目录速查

```
27_SGLang黑客松/
├── AGENTS.md                  ← 本文件
├── PROPOSAL.md                ← P0 已签
├── PREEXISTING.md             ← 赛前已有 vs 赛期新增
├── README.md
├── openspec/                  ← OpenSpec 2.3.0（7 个 change；main specs 还是空）
├── .agents/skills/openspec-*  ← OpenSpec 生成的 skills
├── docs/                      ← 设计、赛规、方案、diagrams、P-1 原文
├── app/                       ← 目前只有旧 review.py；新代码从这里开始
├── data/                      ← 430 场快照、旧数据（勿当新数据）
├── scripts/ bench/ deploy/    ← 旧脚本 / 旧部署（旧流程；需重写）
└── reports/                   ← 旧 smoke 输出
```

## 别做 / 容易踩的坑

- 别把旧「赛事信息质检 / 海关单」的数据 `data/cases.jsonl` 或 `app/review.py` 当新作品的数据/代码。
- 别真的去抓微信公众号 / 不接任何外部 API；公告用本地 mock。
- 别把 5 个 APP 写成 5 套前端 / 原生 iOS App：用 **PWA + 5 个 profile**（2 iPhone 视口 + 3 Android 视口）。
- 别做多个 SG-Agent worker：`thread_store` / `session_store` 内存态，先单 worker；BFF 用 asyncio。
- 别用 `X-Owner-Key` / `owner` / `sandbox` 等 sg-agten 的个人助理接口；不要暴露 `/api/llm/config`。
- 别编性能数字：没有 `runs/<id>/` 实测就写「待测」。
