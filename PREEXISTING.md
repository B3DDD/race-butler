# PREEXISTING · 赛前已有 vs 赛期新增

> 依据《完整赛事规则》：「可以基于已有代码参赛，请在说明文档里写明赛前已有的部分；评审只看赛期内新增的部分。」
> 赛期窗口：**2027-01-11 开赛 → 2027-01-15 24:00（北京时间）**。1/11 打 `contest-base` tag；此后每个完成的 diff 追加到本文件「赛期新增」。
> 本文件最后更新：2026-12-24（赛前）

## 1. 赛前已有（截至 2026-12-24）

### 数据 / 资料

- `data/events_runChina_2026.csv`：430 场 2026 年赛事（2026-12-18 从中国马拉松官网平台公开接口抓取）。
- `data/raw/runchina_competitions.json`：3058 条（2017–2026）原始快照；`*.partial.json` 为抓取临时文件。
- `data/cases.jsonl`、`data/cases_bad.jsonl`、`reports/` 内初始导入的报告均为旧「海关单」选题的历史记录。F02 联调记录另见下文。
- `docs/P-1-跑赛管家/**`：2026-12-23 的 P-1 战略产物（复制自 `32_跑赛管家`；brief、场景、竞品、功能与架构建议、价值 35 回答）；
- 其他 docs：`参赛方案-v3-提交包与缺口.md`、`参赛思路-5APP-Harness-Agent.md`、`云端架构-50人赛事助手.md`、`调优-PLAYBOOK.md`、`AMD-W7900D-调优手册.md`、`five-layers-scoring` 等（设计与学习资料）。

### 旧代码 / 脚本（baseline）

- `app/review.py`：旧「赛事信息质检 / 海关单」复核原型（旧 schema；**不当作本次 P0 产品代码**）。
- `scripts/fetch_runchina_catalog.mjs`、`scripts/probe_catalog.mjs`、`scripts/build_cases.py`、`scripts/make_bad_cases.py`、`scripts/smoke_sglang.py`、`scripts/stub_server.py`。
- `bench/prefix_bench.py`、`bench/prefix.txt`、`bench/results_smoke.json`、`bench/README.md`：0.6B 本机前缀缓存冒烟（不是 35B 实测，也不能当方向二成绩）。
- `deploy/start.sh`、`deploy/docker-compose.yml`、`deploy/Dockerfile`、`deploy/README.md`：旧的海关单流程（要重写；不能直接评审）。
- `docs/90秒视频分镜.md`、`docs/项目方案-赛事信息质检.md`、`docs/赛前计划-1217到0110.md`、`docs/既往比赛与获奖项目.md`：旧选题材料 / 学习资料。

### 外部来源（不在本仓）

- **`C:\Users\drbou\Desktop\sg-agten(1)\sg-agten`**（队友的「SG-Agent 微缩版」，2026-12-21）：**没有复制进本仓**（许可未确认；还有 7.7MB 的 `arc3_duck_harness`）。我们只参考了它的 `agent_loop` / `tool_registry` / `skill_registry` / `/tasklist` 状态机等思路；若赛期要用其代码，先确认授权并写入本文件。
- 2026-12-20 本机 WSL + SGLang 1.0.0 + Qwen3-0.6B 的 smoke：证明 `/health`、JSON Schema 输出能跑（`scripts/smoke_sglang.py`，`bench/results_smoke.json`）。**不是** 35B / W7900D 的实测。
- 赛事规则 / 算力页公开信息（2026-12-24 核对）。

### 2026-12-24 新增（仍然在赛前）

- `PROPOSAL.md`（P0，用户 2026-12-24 签字）；
- `openspec/`（OpenSpec 2.3.0 初始化；7 个 change 的 proposal/spec/design/tasks）；
- `docs/P1-SDD-plan.md`、`docs/API-contract.md`、`docs/参赛方案-v3-提交包与缺口.md`、`docs/方向二-推理优化-计划.md`；
- `docs/P-1-跑赛管家/**`（copy）、`docs/参赛方案-v3` 等。
- `.agents/skills/openspec-*`（OpenSpec 生成）。
- F01 `profile` 已在赛前实现，包含 `app/` 下的 FastAPI 入口、SQLite 表、档案和文档接口、日期规则、删除与审计、合成种子、`scripts/seed_demo.py` 和 `tests/test_profile.py`。不计入赛期新增。
- F02 `season-calendar` 的 `app/race_client.py`、`app/season.py`、赛季关系表、`mocks/race_api.py`、`mocks/seed/`、`scripts/gen_mock_seed.py`、配套测试及 `reports/smoke-season.txt` 已在赛前完成。10 场赛事均为合成样本。

- F03 `timeline` 的 `app/timeline.py`、任务存储与赛季导入联动、合成抽签和领物日期、`tests/test_timeline.py`、`reports/smoke-timeline.txt` 均已在赛前完成。

## 2. 赛期新增（1/11–1/15；待填）

| 日期 | commit | 新增了什么 | 验证 |
|---|---|---|---|
| 2026-12-24（赛前，排除） | `fb52384..984bdab` | F01 档案及测试已纳入基线范围 | `pytest -q` 50 通过，`openspec validate profile --strict` 通过 |
| 2026-12-24（赛前，排除） | `b3b0101..78f8200` | F02 赛历、赛事服务、测试与归档 | `pytest -q` 101 通过，`openspec validate season-calendar --strict` 通过 |
| 2026-12-24（赛前，排除） | `edf8406..a01c586` | F03 时间线、测试与归档 | `pytest -q` 135 通过，`openspec validate timeline --strict` 通过 |
| 1/11 (D1) | `contest-base` | 基线 tag；此时读到的赛前内容 = 上文 | tag |
|  |  |  |  |

> 每次实现一个 OpenSpec change：写一行（commit / 新增文件 / 测试命令）。
> **评审时会按本文件 + git diff 看赛期内新增**；别把赛前 docs 算成赛期成果。

## 3. 第三方 / 许可

- 本仓 `LICENSE`：尚未决定（等 owner）。
- OpenSpec skills：由 OpenSpec CLI 生成（见 `.agents/skills/openspec-*/`）。
- **sg-agten**：许可未确认 → 未入仓、未引入依赖。
- 赛事数据：公开官网平台快照；所有 mock 数据标 `simulated:true`。
