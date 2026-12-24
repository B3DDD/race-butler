# 参赛思路 · 5 个跑者，1 个行程 Agent

> **2026-12-24 补注**：对照 `32_跑赛管家` 的 P-1 产品架构后，这版 5 个 persona 偏「出行 / 酒店」（P-1 的 P1），P-1 的 P0 主干（档案 / 时间线 / 截止提醒 / 资格核查 / 装包）没做。缺口与修正见 **`参赛方案-v3-提交包与缺口.md`**。
>
> 2026-12-23 ｜ 图：[`diagrams/competition-idea-architecture.png`](diagrams/competition-idea-architecture.png)（同目录有 `.svg` / `.html`）
> 部署与安全：`云端架构-50人赛事助手.md` ｜ 数据底座：`项目方案-赛事信息质检.md`（降为底座，不再当唯一主线）

## 一句话

**5 个手机 APP 同时把各自最麻烦的赛事行程交给同一个云端 Harness Agent：它先把需求拆成任务单，再调用本地（离线）赛事 / 交通 / 酒店 / 公告数据逐项求解、做约束校验；同一次 run 的日志进 Dashboard，逐题对照预期答案 + 性能。**

对评委的主张：**不是「会聊天的旅游助手」，而是「5 个 APP 并发下，能对测试集逐题验收的赛事行程任务 Agent」** —— APP 讲闭环故事，Dashboard 拿证据。

## 五个 APP（演示并发 5，条件允许再扩）

| APP | 人设 | 需求举例 | 硬约束 |
|---|---|---|---|
| ① | 上海 · 预算党 | 杭马，1/9 上海→杭州 | 交通 ≤¥600；起点 2km 内住宿 |
| ② | 北京 · 时间党 | 厦马，1/8 北京→厦门 | 最省时；领物前留 2h |
| ③ | 杭州 · 酒店党 | 杭马起点附近 | 4 钻+、评分 ≥4.5、含早、≤¥700、≤1.5km |
| ④ | 家庭 · 亲子 | 带父母 + 孩子 | 家庭房、可取消、≤¥1200、2km 内 |
| ⑤ | 改期 · 盯梢 | 已报名，关注公告 | 本地公告快照 diff → 改期/报名变更提醒 |

五类需求 → 三类任务：**到达路线 ①②、起点酒店 ③④、公告跟进 ⑤**。天气只做提示（降温/下雨 → 多留打车时间），不做核心约束。

## 主链路（图上的 ①–⑥）

1. **需求侧**：5 个 APP 同时 `POST /api/chat`（NDJSON），带 `{user_id, 需求原文, profile}`；profile = 出发地/日期/预算/星级/距离/同行人。**不传身份证、手机号**。
2. **Harness Agent（SG-Agent，1 worker，asyncio）**
   - ① 读懂需求 → `TripBrief`（JSON Schema）——硬约束 / 软偏好分开记
   - ② 生成任务单 → `TaskPlan` 4–6 步，每步 = 目标 + 工具 + 验收
   - ③ 执行工具 → `agent_loop` 工具循环 ≤4 轮
   - ④ 约束校验 → `constraint_check`，硬约束全过才推荐；无解要说无解
   - ⑤ 交付行程卡 → 首选 + 备选 2–3 条、不满足项、证据、时间戳
   - **分工：LLM 只负责懂需求 · 拆任务 · 解释理由；算钱 / 算距离 / 比时间 / 打分 / 硬约束判定 = 确定性代码**
   - 复用 sg-agten：`agent_loop` · `tool_registry` · `skill_registry`（`race-trip-skill`）· `agent_runtime` 的 `/tasklist` 状态机（草稿 → 结构校验 → 最多自动修 1 次）· `harness`（可选）
   - 5 个 APP 用 5 个 `user_id` / `sessionId`；**串话即算失败**
3. **工具 × 本地数据（只读、无外部 API）**
   - 工具：`event_search` / `event_detail` / `announcement_diff` / `route_options` / `hotel_search` / `weather_lookup` / `constraint_check`
   - 数据包：`events_2026`（430 场）· `announcements` · `rail / flights / taxi` · `hotels` · `weather` · `distances`
   - 每条 `source` · `as_of` · `simulated:true`；只读挂载；先冻结再跑测试
4. **模型层**：SGLang · Qwen4-35B 量化 · 1× W7900D 48GB · OpenAI `/v1` · JSON Schema · prefix cache · continuous batching · `max-running-requests 16`
5. **验收层**：测试集先冻结（`cases/*.json` + `expected.json`）→ 独立 `judge.py` 三道闸（G1 期望命中 / G2 硬约束 / G3 证据）→ 同一次 run 的 `run_*.jsonl` → **Dashboard 一屏**：
   - Expected vs Actual：5/5 命中、硬约束、负例
   - 并发甘特：5 路同时开始，规划 / 工具 / 生成
   - 性能：TTFT p50/p95、端到端 p95、tokens、工具调用、429、GPU KV
   - 原始日志：`request_id · user_id · session_id · step · tool · ms · tokens · verdict`
   - **图表里所有性能数字是“待测”占位，不是实测值**
6. **数据底座**：赛事信息质检（离线批量）：目录 / 公告原文 → SGLang 抽 12 字段（JSON Schema）→ 实体对齐 → 冲突 / 时效 → `events + evidence` → 给工具用。**质检管事实，cases 管规划。**

## 判定与验收（先冻结，后跑）

| 闸 | 判什么 | 例 |
|---|---|---|
| G1 期望 | 命中 golden（允许并列的备选集合） | ① 首选 = Gxxx + 打车；总价 ≤¥600 |
| G2 约束 | 硬约束 100% 通过 | 酒店：4 钻+、含早、≤¥700、≤1.5km |
| G3 证据 | 数值来自工具；无数据必须说无解 | evidence.source + as_of 存在 |

- 展示的 5 个 case 作 **hold-out**，不拿它们调 prompt。
- 至少 2 个负例：约束无解 / 数据缺失 —— 答“无解”也要算对。
- 期望值由数据 + 明确评分公式**预先**算好，不拿模型输出反推。
- 性能：并发 1 → 5 → 10（可再扩），每档 ≥3 次、预热后跑、报 p50/p95；保留失败/429 样本。

## 边界（不许吹）

- 不用外部天气 / 地图 / 酒店 / 铁路 API，全部本地**模拟或快照**数据，如实标 `simulated`。
- “长期跟进公众号” = 对本地公告快照做订阅 + 每日 diff；赛期没法真的连微信或跑很多天。
- 5 并发是**演示**；50 用户是设计容量（`云端架构-50人赛事助手.md`）。
- 本机 0.6B 只验管道，不验“智能”；Qwen4-35B 的能力 / 延迟赛期实测。
- 图中提到的 `cases/`、`judge.py`、`run_demo.py`、`scripts/loadtest_5apps.py` 等是**待建**产物，截至 2026-12-23 尚未创建。

## 18 天安排（12/24 → 1/10）

| 时间 | 里程碑 | 验收 |
|---|---|---|
| 12/24–12/26 | 定 scope（ADR）、5 persona、数据 schema | 一页纸 + schema 冻结 |
| 12/27–12/29 | 模拟数据包 + 6 个工具 + 单测；`cases/expected` 冻结 | 5 个 persona 的 golden 答案可复现 |
| 12/30–1/2 | SG-Agent 接 `race-trip` skill、tasklist 外壳、0.6B 单请求 E2E | 一条请求返回行程卡 |
| 1/3–1/5 | 5 / 10 并发 harness，压测、修状态隔离 | 5/5 成功 + 报告 |
| 1/6–1/7 | Dashboard 一屏 + PWA / 5 个 profile | 断网演示一遍 |
| 1/8–1/10 | 断网演练、备份、90 秒视频、预演 | 不联网可跑 |

---

**状态**：设计图 + 本页。未改 SG-Agent 源码、未建数据/脚本。方向确认后再开工。
