# docs 索引 · 跑赛管家（Build on SGLang）

> 2026-12-24 ｜ 先看根目录 `AGENTS.md` 与 `PROPOSAL.md`。

## 当前有效（按读的顺序）

| 文件 | 是什么 | 状态 |
|---|---|---|
| `P1-SDD-plan.md` | **P1 SDD 计划**：7 个 change、顺序、工程底座 E1–E9 | 最新（2026-12-24） |
| `API-contract.md` | 跨 change 的对外 API 契约 v1 | **冻结，改前问人** |
| `参赛方案-v3-提交包与缺口.md` | 赛规 → 提交包 / P-1 缺口 / mock API / Dashboard / SGLang 部署 | 最新大设计（含决策记录） |
| `方向二-推理优化-计划.md` | 方向二：Dockerfile + 固定 Qwen4-35B Q4 + 实验计划 | 最新（用户已决定做） |
| `P-1-跑赛管家/` | P-1 原文：brief、场景、竞品、功能架构、价值 35 回答 | 2026-12-23 |
| `云端架构-50人赛事助手.md` | 50 人云端部署 / 安全 / 限流（生产形态） | 2026-12-23；赛期用单机 BFF 简化 |
| `参赛思路-5APP-Harness-Agent.md` | v2 的 5 APP 叙事（旧任务表；已被 v3 的 P0 改版取代） | 顶部有补注 |
| `diagrams/competition-idea-architecture.{png,svg,html}` | 参赛思路图 — **2026-12-24 已按 P0 改版**（5 个赛季多赛跑者：赛历时间线 / 公告变更 / 资格核查 / 中签彩蛋 / 装包） | 最新 |
| `diagrams/cloud-architecture-50users.*` | 50 人云端架构图 | 2026-12-23 |
| `diagrams/five-layers-scoring.*` | 五层定位与评分 | 2026-12-18 |
| `AMD-W7900D-调优手册.md` · `调优-PLAYBOOK.md` | 调优知识（方向二/线上参考） | 2026-12-22 |

## 旧选题（保留为历史，不要当本次作品）

| 文件 | 说明 |
|---|---|
| `项目方案-赛事信息质检.md` | 旧「赛事信息质检」（1000 用户）一页纸 |
| `90秒视频分镜.md` | 旧质检版分镜（要重写） |
| `赛前计划-1217到0110.md` | 旧赛前总体计划（日期仍可参考；主线以 P1-SDD-plan 为准） |
| `参赛思路-5APP-Harness-Agent.md` | v2 5 APP + 出行任务 → 被 v3 的 P0 改版部分取代 |
| `backup-海关单方案/` | 更早的海关单材料 |
| `archive/README-旧-20261218.md` | 旧 README（赛事信息质检版） |

## 图 & 其它

- `diagrams/five-layers-scoring.*`（五层）
- `diagrams/cloud-architecture-50users.*`（50 人云架构）
- `diagrams/competition-idea-architecture.*`（5 APP 参赛思路 v2）
- 所有图 `.png` 为放到文档的版本，`.svg` 可编辑，`.html` 为可打开查看。

## 已知不一致（先记着，别用来写提交文档）

1. `参赛思路-5APP-Harness-Agent.md` 正文还是 v2 的 5 个出行 persona；**图已在 12-24 按 P0 改版**（赛历+时间线 / 公告变更 / 资格核查 / 中签 24h 彩蛋 / 装包清单，见 `PROPOSAL.md`），以 v3 / PROPOSAL 为准。
2. 旧 `README` 里「1000 用户设计容量」「492 场 vs 430 场」等是旧选题口径；本作品按 P-1 的赛季多赛 ICP 讲，不再拿 1000 用户当主叙事。
3. `deploy/start.sh`、`app/review.py` 还是旧流程 —— 一键脚本必须重写。
