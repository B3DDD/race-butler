# P1 SDD 计划 · 跑赛管家（P0 切片）

> 2026-12-24 ｜ OpenSpec 2.3.0 · spec-driven schema · 7 个 change 中 3 个已归档，4 个待实现
> 入口：`PROPOSAL.md`（P0，已签）→ 本文件 → 对应 change 的 `design.md` / `tasks.md`
> 读 `docs/参赛方案-v3-提交包与缺口.md` 了解赛规、mock API、Dashboard、SGLang 部署。

## 0. 状态

| 项 | 状态 |
|---|---|
| P-1 | 完成（`docs/P-1-跑赛管家/`） |
| P0 | 已签（`PROPOSAL.md`） |
| P1 SDD | [profile 16 项](../openspec/changes/archive/2026-12-24-profile/tasks.md)、[season-calendar 11 项](../openspec/changes/archive/2026-12-24-season-calendar/tasks.md)、[timeline 12 项](../openspec/changes/archive/2026-12-24-timeline/tasks.md)已完成 |
| 实现 | 赛前已完成 [F01 档案](../openspec/specs/race-profile/spec.md)、[F02 赛历](../openspec/specs/season-calendar/spec.md)、[F03 时间线](../openspec/specs/race-timeline/spec.md)。下一项为 `deadline-reminder` |

## 1. 7 个 P0 change（推荐执行顺序）

| 顺序 | change | capability | P-1 | 主要用在哪道演示题 |
|---|---|---|---|---|
| 1 | [x] `profile` 已归档 · `645769d` | `race-profile` | F01 | ③ 资格核查 |
| 2 | [x] `season-calendar` 已归档 · `78f8200` | `season-calendar` | F02 | ① 赛历 |
| 3 | [x] `timeline` 已归档 · `a01c586` | `race-timeline` | F03 | ① 时间线 |
| 4 | `deadline-reminder` | `deadline-reminder` | F04 | ① 今天 / ④ 中签 24h |
| 5 | `eligibility-check` | `eligibility-check` | F05 | ③ 资格核查 |
| 6 | `change-watch` | `change-watch` | F06 | ② 公告变更 / ⑤ 装包 |
| 7 | `packing-list` | `packing-list` | F07 | ⑤ 装包 |

### F01 验收记录 · 2026-12-24

| 阶段 | commit SHA | 结果 |
|---|---|---|
| 实现 | `73136c2bc846fb946026b4bb72e32eee4aace2b1` | 档案与文档、有效期、用户隔离、导出、删除和审计。[接口示例与测试对照](../openspec/changes/archive/2026-12-24-profile/design.md) |
| 验收 | `984bdab0b5fd422cb04db45d835d459a24b250d6` | `pytest -q tests/test_profile.py` 和 `pytest -q` 各 50 项通过，归档前 `openspec validate profile --strict` 通过 |
| 归档 | `645769d790c361f0899a3ec9cd76e296cb10699d` | `openspec archive profile --yes` 合并 6 条要求、11 个场景，`openspec validate --specs --strict` 通过 |

### F02 验收记录 · 2026-12-24

| 阶段 | commit SHA | 结果 |
|---|---|---|
| 实现 | `ed9b9d35322a957e437f97be2380bd65e15be90e` | 本地赛事服务、按来源核验的赛事卡、批量导入、赛季排序与 ISO 周冲突。[接口示例与测试对照](../openspec/changes/archive/2026-12-24-season-calendar/design.md) |
| 联调 | `7d8c9d7a581d298f27f3b9c058f11f4d2dcfe8e1` | [五用户 curl 记录](../reports/smoke-season.txt)。小周一次导入 9 场，苏州和无锡同属 `2027-W10` |
| 验收 | `7d6ab261e27296a561c1ff927ace065854eef146` | `pytest -q tests/test_season_calendar.py` 51 项通过，`pytest -q` 101 项通过，归档前 `openspec validate season-calendar --strict` 通过 |
| 归档 | `78f8200d3e3854c9b8e343f3602cdf4bf794ce5d` | `openspec archive season-calendar --yes` 合并 4 条要求、5 个场景，`openspec validate --all --strict` 7 项通过 |

工程底座已包含 BFF、SQLite、五份合成档案和文档、本地 `race-api` 列表与详情。F02 的五用户验收通过 API 导入各自赛季，其余模拟服务和完整五题演示仍待实施。

### F03 验收记录 · 2026-12-24

| 阶段 | commit SHA | 结果 |
|---|---|---|
| 实现 | `f1b9e46ae8bc6be63e61a53003e8d4f28ac3d606` | 赛季导入生成六类任务、按日期查询、今日待办、完成与撤销。[接口示例](../openspec/changes/archive/2026-12-24-timeline/design.md) |
| 联调 | `31fd8a7effef736162ce52e115a82fca80334982` | [五用户 curl 记录](../reports/smoke-timeline.txt)。小周 9 场生成 37 项任务，重启后进度保留 |
| 验收 | `55a878cbdbd0685012331c2f902d34fb0fd372ca` | `pytest -q tests/test_timeline.py` 34 项通过，`pytest -q` 135 项通过 |
| 严格校验 | `8057773f56304657813fc8de3b564ebf60514a95` | 归档前 `openspec validate timeline --strict` 通过 |
| 归档 | `a01c5868084c27bf29ffed46fabe284132336827` | 合并 5 条要求、8 个场景，`openspec validate --all --strict` 7 项通过 |

## 2. 怎么执行一个 change（一次只做一个）

```bash
# 在仓库根目录执行
change=deadline-reminder
openspec list
openspec status --change "$change"
openspec instructions apply --change "$change"
# 按 openspec/changes/$change/tasks.md 逐项实现、验证和勾选
pytest -q
openspec validate "$change" --strict
openspec archive "$change" --yes
```

- **一次只 apply 一个 change**；不要同时改多个。完成一个 → archive → 下一个。
- `proposal.md` / spec 的「对外接口 / 成功标准」是契约：要改先在 issue/对话里停下问用户。
- 每个任务都写了「验证：…」；没有测试/命令输出不算完成。
- `openspec archive` 之后：更新本文表格（加 commit sha），并继续。
- 实现细节（文件名、函数、测试结构）由实现者决定，但不要改 `docs/API-contract.md` 已冻结的响应字段。

## 3. 工程底座（不是 7 个 P0 feature 之一，但赛期必须做）

在第一个 P0 change 前/同时先立起来。参考 `docs/参赛方案-v3-提交包与缺口.md` §3–§7。

| # | 底座 | 最小验收 | 建议实现 |
|---|---|---|---|
| E1 | 四个 mock API | 8101–8104 各 GET → 200；响应含 `data/evidence/as_of/simulated` | `mocks/race_api.py`、`geo_api.py`、`transport_api.py`、`hotel_api.py` + `mocks/seed/*.json` + `scripts/gen_mock_seed.py` |
| E2 | 5 个 demo 用户与 seed | `u01..u05` 各有：档案、赛季、证书/体检、关注；再运行 seed 不重复 | `scripts/seed_demo.py` |
| E3 | BFF 基础 | `GET /healthz` → 200；`X-Demo-User` 缺 → 401；身份校验、统一错误体 | `app/butler_api.py`（`profile` 的 tasks 会建起点） |
| E4 | PWA | `/` 可打开；5 个设备 profile；「今天要做什么」第一屏 | `app/static/index.html` 等；**无 CDN** |
| E5 | Agent 编排 | 5 个演示题每一个有 `POST /api/task/run`（或等价），返回 JSON、用到 SGLang | 见 `docs/参赛方案-v3-提交包与缺口.md` §7；可用 `agent_loop` 或自己写最小 loop |
| E6 | 一键启动 | 新机器断网 `bash start.sh` → 8000 可访问；`--stop` 可停；日志在 `logs/` | 覆盖旧 `deploy/start.sh`（旧的是海关单流程） |
| E7 | 验收 Dashboard | 从 `runs/<run_id>/` 生成静态 HTML：expected vs actual、5/5、逐条约束 | `scripts/build_acceptance_dashboard.py` |
| E8 | 性能 Dashboard | 同一次 run 的 TTFT / 总时延 / tok/s / 429 / KV / 甘特；1/5/10 并发 + ≥3 次 | `scripts/perf_capture.py`、`scripts/build_perf_dashboard.py` |
| E9 | 测试与禁网自检 | `pytest -q` 全绿；无外网时一键与 5 并发冒烟通过 | `tests/`、`scripts/smoke_e2e.py` |

> 这些 backlog 还没写成 OpenSpec change（可后续 `openspec new change`）；先按本表做。
> **方向二**：必须做，见 `docs/方向二-推理优化-计划.md` 与 `direction2/`。
> **规则禁止改方向二模型/量化**：Qwen4-35B Q4 原样，不改权重。

## 4. 五道演示题（P0 改版；2 iOS 视口 + 3 Android 视口）

| # | 用户 | 一句话任务 | 覆盖 |
|---|---|---|---|
| ① | 小周（赛季 9 场，2 场同周末） | “把我这 9 场排进时间线：同周末冲突、这周该做什么” | F02 · F03 · F04 |
| ② | 阿玲（8 场，2 场公告更新过） | “这两场公告改了什么？哪些跟我有关？” | F06 · F02 |
| ③ | 老吴（想报 6 场） | “按我的证书/体检有效期，哪些能报、还缺什么？” | F05 · F01 |
| ④ | 小雅（刚中签 1 场，跨城） | “中签后 24 小时，先订哪班车、住哪儿？”（P1 彩蛋，用 mock） | F04 + P1 |
| ⑤ | 大鹏（赛前 1 周，越野） | “强装/路书变了什么？帮我核一遍装包清单” | F06 · F07 |

数据全部合成 / 快照；对外说「PWA 的 5 个手机客户端（2 iOS 视口 + 3 Android 视口）」。

## 5. 还没做 / 要记住的

- `docs/API-contract.md` 是跨 change 的对外契约；改它 = 停下来问人。
- 验收用例 `cases/` 与 `expected.json` 尚未创建（先由人验收再冻）；成功标准沿用 P-1，不宣称已达成。
- 赛期 1/11 打 `contest-base` tag；赛前完成的东西要写进 `PREEXISTING.md`。
- 方向二与主线并行：D1 量 baseline → D3 前只做一两项安全调参 → D4 定 Dockerfile → D5 封版。
