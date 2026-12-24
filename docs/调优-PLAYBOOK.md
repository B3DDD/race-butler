# 调优 Playbook：先看什么 → 再调什么（W7900D + SGLang）

> 原则：**先测基线 → 再定位瓶颈 → 只动一个变量 → 用同一把尺子复测**。
> 没有 baseline 的优化不叫优化；没记录版本的 benchmark 不可复现。
> 目标：主线 85 分先拿稳；下面是方向二（15 分）的调优顺序。

## 0. 调优的七个关口（按顺序，不跳）

| 关 | 看什么（指标/现象） | 用什么看 | 判断 | 调什么 | 验收 |
|---|---|---|---|---|---|
| **G0 环境** | `/health` 能不能 200；`rocminfo` 是否见 gfx1100；ROCm/SGLang/torch 版本；OOM/缺库 | `rocm-cli`（`rocm examine/diagnose`）+ 启动日志 | 起不来 → 先修环境，不谈性能 | 缺库/驱动/内存参数（`--mem-fraction-static` 降） | `/health` 200；1 条 chat 成功 |
| **G1 基线** | **吞吐 (req/s, tok/s)**、**TTFT**、**TPOT/ITL**、失败率、显存占用 | `sglang.bench_serving`；`bench/prefix_bench.py` | 记下 S1/S8/Smax 三档 + 版本（ROCm、SGLang、model、quant、flags） | 什么都不改 | `bench/results_baseline.json` |
| **G2 正确性** | 精度 | `sgl-eval`（1000 题） | 先确认基线没掉点 | 别动 | 基线分数记下 |
| **G3 定位** | 时间花在哪：prefill 还是 decode？哪几个 kernel 最热？带宽/算力利用率？ | `magpie benchmark` + TraceLens roofline；`rocprof-compute` speed-of-light；SGLang 的 metrics/trace | 瓶颈是 **memory-bound（decode GEMM/attention）** 还是 **compute** 还是 **调度/CPU** | —（先只诊断） | 写一张“瓶颈 + 证据”表 |
| **G4 调整（最便宜的先动）** | 见下方决策表 | 每改一个变量跑一次 G1 | 一次只动一个 | 见决策表 | `results_<tag>.json` |
| **G5 复验** | 吞吐、延迟、精度 | 同 G1+G2 | 只有**端到端**提升才算；波动内不算 | 保留或回滚 | A/B 数字对比 |
| **G6 固化** | 结论 | 写进 docs + issue/PR | — | 记录 flags 与版本 | 可复现命令 |

## G4 决策表：看到什么 → 怎么调

| 你看到的 | 大概率原因 | 先调（按成本从低到高） |
|---|---|---|
| **TTFT 高**，TPOT 正常 | prefill 贵 | 前缀缓存（同源模板放前面）→ `--chunked-prefill-size` → 缩短 system prompt → attention backend |
| **TPOT 高**（每个 token 慢） | decode 带宽受限 | 量化（AWQ/FP8）→ KV cache dtype → 并发/批大小 → 换 attention backend → CUDA graph / torch compile |
| 吞吐上不去，队列排长 | 调度 | `--max-running-requests` ↑、`--mem-fraction-static` ↑、`--chunked-prefill-size`、`--schedule-policy` |
| GPU 利用率不高，但请求在跑 | CPU/launch 开销 / 小 kernel | CUDA graph（若支持）→ `--enable-torch-compile`→ Triton backend → stream interval |
| 一开大并发就 OOM | KV 显存 | `--mem-fraction-static` 降、`--context-length` 降、KV dtype、并发上限 |
| 精度掉 | 量化 | 换 scheme（FP8→AWQ…）、调 exclusions、看 sgl-eval 分数（掉 2 点扣一半） |
| MoE 模型起不来 | gfx1100 known issue（#30245） | 非 fused MoE backend / 换 dense 模型；别硬堆 |
| 想要“再快 1.15×+” | kernel 层 | AITER（若镜像已带）→ hk-dsl（社区，RDNA 专用）→ 改 kernel（时间不允许就放弃） |

**关键判断：** RDNA3 的 decode 是 **memory-bound**，而社区实测 W7900D 上 SGLang 的 decode GEMM 只用 **38–44% 显存带宽** → 带宽利用是主要优化空间（量化/更快的 decode kernel）。

## 这 4 个 AMD skill 各自用在哪一环（已读源码级 SKILL.md）

| Skill | 何时用（关卡） | 实际做的事 | 对 W7900D + 本次比赛 |
|---|---|---|---|
| **`rocm-doctor`** | **G0**，只在“ROCm/HIP/torch 起不来”时 | 驱动 `rocm` CLI：`rocm examine` / `rocm diagnose --symptom` / `rocm fix`；覆盖 WSL2、容器、PyTorch/vLLM 报错；**闭合目录，不猜** | ✅ 有用。**不是性能工具**。我们 WSL 装 sglang 时的 gcc/ninja/nvcc/头文件问题它会帮诊断（但竞赛用统一镜像，大概率用不上） |
| **`magpie-kernel-evaluator`** | **G1 基线 + G3 定位** | ① benchmark vLLM/SGLang/Atom（吞吐/TTFT/TPOT）② torch trace → TraceLens：prefill/decode 分段、roofline、kernel gap 分析 ③ 对比/验证 kernel 变体 | ✅ **最该装的一个**。`pip install git+https://github.com/AMD-AGI/Magpie.git`；先确认当前镜像里能否装（离线环境要提前装） |
| **`geak-workload-optimizer`** | **G4 高级**（想要自动搜索配置 + kernel） | GEAK 多 agent 编排 `e2e_workflow`：基线 → profiling → **ConfigSweep** → 调优 → kernel 优化 → 最终 A/B 验证；需要 Node.js + 已登录的 agent CLI（codex/claude） | ⚠️ 高风险：README 写 **Instinct** 为主，RDNA3 支持未确认；**赛期离线环境里未必能起 agent**。当“锦上添花”不当主线 |
| **`quark-torch-llm-ptq`** | **G4/G5** 量化（想自己量时） | AMD Quark PTQ 全流程：模型 intake → 量化计划（FP8/INT4/…）→ 生成 quark-cli 命令 → 执行 → 验证；4 个确认点 | ⚠️ 若官方给的模型已是量化版 → **不需要**；自己量要花时间且掉点风险高。**先 sgl-eval，再决定** |

### 另外可以搭配的（不一定是这 4 个）

| Skill | 用途 |
|---|---|
| `serving-llms-on-instinct` | Instinct 的 vLLM 起步；**SGLang 还在 later phases** → 我们不适用 |
| `hyperloom-workload-optimizer` | Instinct only → 不适用 |
| `rocprof-compute-*`（speed-of-light / roofline / memory / PC sampling） | 比 Magpie 更深的 kernel 剖析 → G3 的“专家版” |
| `rocprofiler-systems-*`、`rocprofiler-pc-sampling` | 系统级 / 指令级采样 |
| `tracelens-analysis-orchestrator` | 从 trace 生成可读的性能报告 |
| `quark-install` | 装 Quark（quark-torch-llm-ptq 的前置） |

## 一句话回答“先看哪个再看哪个”

> **G0 `/health` → G1 `bench_serving` 三档 → G2 sgl-eval 正确性 → G3 `magpie`/TraceLens 找瓶颈 → G4 逐项调（前缀缓存 → 并发/显存 → attention backend → 量化）→ G5 复测 → G6 记录。**
> 工具顺序：`rocm-doctor`（只在坏了时）→ `magpie`（看）→ `quark`（量化，可选）→ `geak`（自动搜索，可选/高风险）。

## 赛期 5 天怎么排

| 天 | 调优动作 |
|---|---|
| D1 | 起服务 → `/health` → 冒烟；记录 ROCm/SGLang/模型版本 |
| D2 | 模型稳定后先跑 `sgl-eval` 基线 + `bench_serving` S1/S8/Smax → `results_baseline.json` |
| D3 | 业务跑通（审单 app）；确认 MoE/dense、前缀缓存开/关 |
| D4 | Magpie/TraceLens 找瓶颈 → 调（一次一个变量）→ `results_<tag>.json` |
| D5 | 只留有效改动；写结果表 + Dockerfile digest + 备份 |

## 注意

- 每次实验**只改一个变量**，记录 flags 和版本；
- **端到端提升**才算（单独 kernel 快不算，GEAK 的 README 也这么讲）；
- 精度必须先有 baseline；掉 2 点扣 50% 那 15 分，别得不偿失；
- 时间不够：**优先级 主线 85 > 方向二 15**。
