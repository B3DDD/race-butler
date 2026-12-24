# 跑赛管家 · race-butler

> **Build on SGLang 黑客松**（2027-01-11 → 01-15 开发，01-15 24:00 提交，01-17 路演）
> 给「**赛季多赛发烧友**」的**报名之后**个人参赛计划助手 ——「报名之后，交给我。」

**不是**报名平台、不是计时 App、不是训练计划。跑着一个赛季 8–10 场的人，会在备忘录里建 10 个事项、反复翻公众号确认时间地点；跑赛管家把「报名之后的所有事」收进一张只属于他的赛季时间线。

## 现在到哪一步

| 阶段 | 状态 |
|---|---|
| P-1 战略 | 完成：`docs/P-1-跑赛管家/`（ICP、场景、竞品、功能架构、价值 35 回答） |
| P0 定义 | **已签**：`PROPOSAL.md`（用户 2026-12-24 批准「按 P-1 的 P0 把 5 题改回来」） |
| P1 SDD | F01 个人参赛档案、F02 赛事卡与赛历、F03 参赛时间线已实现并归档，另 4 个变更待实现。进度见 [P1 计划](docs/P1-SDD-plan.md) |
| 方向二 | **已决定要做**：`docs/方向二-推理优化-计划.md`（固定 Qwen4-35B Q4 + Dockerfile） |
| 旧「赛事信息质检」 | 保留为历史资料；`app/review.py` 是旧 schema，**不是本作品** |

## 先读（给人 / Codex）

1. [`AGENTS.md`](AGENTS.md) — **给 Codex 的入口**：必读、硬约束、工作方式、第一条指令
2. [`PROPOSAL.md`](PROPOSAL.md) — P0 已签：7 个功能、边界、成功标准
3. [`docs/参赛方案-v3-提交包与缺口.md`](docs/参赛方案-v3-提交包与缺口.md) — 官方赛规、P-1 缺口、一键启动、mock API、性能 Dashboard、SGLang 部署
4. [`docs/P1-SDD-plan.md`](docs/P1-SDD-plan.md) — 7 个 change 的执行顺序 + 工程底座 E1–E9
5. [`docs/API-contract.md`](docs/API-contract.md) — 对外接口契约（**改了要问人**）
6. [`PREEXISTING.md`](PREEXISTING.md) — 赛前已有 vs 赛期新增（赛规要求披露）

## 7 个 P0 change（OpenSpec）

| # | change（`openspec/changes/`） | P-1 | 用来回答的演示题 |
|---|---|---|---|
| 1 | [`profile` — 个人参赛档案（已归档）](openspec/specs/race-profile/spec.md) | F01 | ③ 资格核查 |
| 2 | [`season-calendar` — 赛事卡与我的赛季赛历（已归档）](openspec/specs/season-calendar/spec.md) | F02 | ① 赛历 |
| 3 | [`timeline` — 我的参赛时间线（已归档）](openspec/specs/race-timeline/spec.md) | F03 | ① 时间线 |
| 4 | `deadline-reminder` — 截止日提醒 / `.ics` | F04 | ① 今天 / ④ 中签 24h |
| 5 | `eligibility-check` — 资格与材料核查（规则，不靠 LLM） | F05 | ③ 资格核查 |
| 6 | `change-watch` — 公告 / 路书 / 强装 变更追踪 | F06 | ② 公告变更 |
| 7 | `packing-list` — 装包 / 强装清单 | F07 | ⑤ 装包 |

```bash
openspec list
openspec status --change deadline-reminder
openspec instructions apply --change deadline-reminder
```

**一次只做一个 change**：按 `docs/P1-SDD-plan.md` 的顺序 → `pytest` → `openspec validate <name> --strict` → `openspec archive <name> --yes`。

## 5 道演示题（2 个 iPhone 视口 + 3 个 Android 视口，PWA）

| # | 用户 | 一句话任务 | 覆盖 |
|---|---|---|---|
| ① | 小周（赛季 9 场，2 场同周末） | “把我这 9 场排进时间线：同周末冲突、这周该做什么” | F02 · F03 · F04 |
| ② | 阿玲（8 场，2 场公告更新过） | “这两场公告改了什么？哪些跟我有关？” | F06 · F02 |
| ③ | 老吴（想报 6 场） | “按我的证书/体检有效期，哪些能报、还缺什么？” | F05 · F01 |
| ④ | 小雅（刚中签 1 场，跨城） | “中签后 24 小时，先订哪班车、住哪儿？”（P1 彩蛋） | F04 + P1 |
| ⑤ | 大鹏（赛前 1 周，越野） | “强装/路书变了什么？帮我核一遍装包清单” | F06 · F07 |

- 「APP」= 一套 **PWA** + 5 个设备 profile（**不做原生 iOS/Android 模拟器**）。
- 全部离线：mock API（race 8101 / geo-weather 8102 / transport 8103 / hotel 8104），数据标 `simulated:true`。

## 赛规硬约束（2026-12-24 核对）

- **开发 5 天**：1/11–1/15；**1/15 24:00 提交截止并清空实例**；1/16 离线检查与初筛；1/17 路演 5 分钟 + 3 分钟问答。
- 每队 1 个实例：**2 张 W7900D 中只有 1 张给队伍**（另一张是 AMD 预置 Local Agent）；100GB 内存、~300GB 本地盘、25GB 持久盘。
- 提交：**代码仓库 + commit、90 秒视频、说明文档（含一键启动脚本）**；方向二另交 Dockerfile。
- **评审只看赛期新增**；不得依赖外部 API；模型推理必须由自建 SGLang 完成。详见 `docs/参赛方案-v3-提交包与缺口.md` §1。

## 仓库地图

```
27_SGLang黑客松/
├── AGENTS.md                 ← Codex 先读
├── PROPOSAL.md               ← P0 已签
├── PREEXISTING.md            ← 赛前/赛期披露
├── README.md                 ← 本文件
├── docs/                     ← 方案、P-1 原文、赛规、图、方向二计划
│   ├── P-1-跑赛管家/           ← 2026-12-23 的 P-1 材料（copy）
│   ├── P1-SDD-plan.md
│   ├── API-contract.md
│   ├── 参赛方案-v3-提交包与缺口.md
│   ├── 方向二-推理优化-计划.md
│   └── diagrams/             ← five-layers / cloud / competition-idea
├── openspec/                 ← 4 个待实现变更、F01–F03 的归档和主规格
├── .agents/skills/openspec-*  ← OpenSpec 生成的 skills（codex + dsh）
├── app/                      ← 档案与赛历 BFF、SQLite、种子及旧 review.py
├── mocks/                    ← 只读 race-api 和 10 场合成赛事
├── data/                     ← 430 场快照、旧 QA 数据（勿当新数据）
├── scripts/ bench/ deploy/   ← 旧脚本/旧部署（旧选题；将重写）
├── reports/                  ← 旧 smoke 输出
└── 学习路径.md
```

## 本地运行档案、赛历与时间线

使用 Python 3.10+，在开发环境提前准备 `requirements-dev.txt` 中的依赖。仓库根目录下运行以下命令。种子只补齐演示档案，保留已修改或主动删除的内容。

```bash
python -m app.seed
python -m uvicorn mocks.race_api:app --host 127.0.0.1 --port 8101
# 在另一个终端启动 BFF
python -m uvicorn app.butler_api:app --host 127.0.0.1 --port 8000
```

另开终端核对。仅使用合成数据，`X-Demo-User` 仅用于本机演示。见[档案示例](openspec/changes/archive/2026-12-24-profile/design.md)、[赛历示例](openspec/changes/archive/2026-12-24-season-calendar/design.md)和[五用户实测](reports/smoke-season.txt)。若更换赛事服务端口，启动 BFF 前将 `RACE_API_URL` 设为对应的本机地址。

```bash
curl -sS http://127.0.0.1:8000/healthz
curl -sS -H 'X-Demo-User: u03' 'http://127.0.0.1:8000/api/profile?today=2027-01-11'
curl -sS -H 'X-Demo-User: u01' 'http://127.0.0.1:8000/api/races?month=2027-03'
curl -sS -H 'X-Demo-User: u01' -H 'Content-Type: application/json' \
  -d '{"race_ids":["run-2027-suzhou","run-2027-wuxi","run-2027-nanjing"]}' \
  http://127.0.0.1:8000/api/season/races
curl -sS -H 'X-Demo-User: u01' http://127.0.0.1:8000/api/season
curl -sS -H 'X-Demo-User: u01' 'http://127.0.0.1:8000/api/timeline/today?today=2027-03-06&window=7'
pytest -q
openspec list
openspec validate --all --strict
```

已有赛季可以重复导入相同的 ID 补齐任务，已完成的进度会保留。详见[时间线接口](openspec/changes/archive/2026-12-24-timeline/design.md)与[五用户联调记录](reports/smoke-timeline.txt)。

参考：[完整赛事规则](https://zero-to-sglang.datawhale.cc/ch/hackathon/rules.html) · [算力使用须知](https://zero-to-sglang.datawhale.cc/ch/hackathon/compute.html)

## 声明

- 赛事数据为公开来源快照（中国马拉松官网平台，2026-12-18 抓取）；其它 mock 数据全部合成并标 `simulated:true`。
- 所有性能数字目前是「待测」，**没有实测不要写数字**。
- P-1 的成功标准是 P2 的验收口径，赛期内不宣称已达成。
