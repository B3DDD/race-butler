# AMD Radeon PRO W7900D · 配置 + 调优手册（2026-12-22）

> 为 Build on SGLang 比赛准备：每队 1×W7900D 48GB，统一镜像，赛期 1/11–1/15。
> 数据来源公开资料，已标注；**未在真卡上验证的项标注“待实测”**。

## 一、这张卡是什么

| 项 | 值 |
|---|---|
| 型号 | AMD Radeon PRO **W7900D**（W7900 的中国区衍生版，规格相同） |
| 架构 / 工艺 | RDNA 3 · Navi 31 · TSMC 5nm GCD + 6nm MCD |
| 计算单元 | **96 CU** / 6,144 流处理器 / 96 光追加速器 / 192 AI 加速器 |
| 显存 | **48 GB GDDR6 ECC**，384-bit，**864 GB/s**，96 MB Infinity Cache |
| 算力 | ~106 TFLOPS（FP16 向量） |
| 功耗 | **295 W TBP**，双 8-pin，建议电源 750W |
| LLVM target | **gfx1100**（和 W7900 / RX 7900 同架构） |

**关键含义**：
- 这是 **RDNA3 工作站卡，不是 CDNA（Instinct MI300/MI350）** → 很多 AMD 官方“server skill”说的是 Instinct，**不能照搬**；
- **48GB 显存很大**：Qwen4-35B / DaisyRose-27B 量化后单卡绰绰有余 → 能开大 KV cache、并发高；
- 带宽 864GB/s 是主要瓶颈（decode 阶段是 memory-bound）→ 调优要盯 **吞吐/显存带宽利用**，不是 FLOPS。

## 二、AMD 有没有像 NVIDIA skills 的调优项目？——**有**

### 1) `amd/skills`（AMD 官方 Agent Skills 仓库，MIT）

- 与 NVIDIA skills 同格式，可被 Claude Code / Codex / Cursor / Gemini CLI 等用；`npx skills add amd/skills` 安装（本机用 DSH 自带 pnpm 的 `dlx`）。
- 三大类：client-native（Ryzen AI）、cross-stack、server-native（Instinct/EPYC）。
- 与调优直接相关的（**注意多数写 Instinct，W7900D 要挑**）：

| Skill | 干什么 | 对 W7900D 可用性 |
|---|---|---|
| `geak-workload-optimizer` | 用 GEAK 做**整模型推理优化**（vLLM / SGLang / ATOM）：profile、调配置、优化 kernel、验证端到端收益 | 看 GEAK 支持；GEAK V5 文档写 **AMD Instinct** → 对 RDNA3 不确定，**待实测** |
| `geak-kernel-optimizer` | 单 kernel / 融合算子优化（HIP/Triton/FlyDSL/CK） | 偏 Instinct |
| `magpie-kernel-evaluator` | kernel 正确性/性能评估、**vLLM/SGLang benchmark**、TraceLens、torch-trace 差距分析 | 大概率可用（benchmark 通用） |
| `hyperloom-workload-optimizer` | 端到端吞吐优化 | Instinct（**不要用**） |
| `rocprof-compute-*`（5 个） | Speed-of-light、roofline、内存层级、PC sampling | 工具本身支持 RDNA？待查；值得试 |
| `rocprofiler-systems-*`、`rocprofiler-pc-sampling` | 系统级 profiling / PC 采样 | 同上 |
| `quark-install`、`quark-torch-llm-ptq` | AMD Quark 量化（FP8/INT4…） | **很可能有用**：量化选型/验证 |
| `rocm-doctor` | 诊断 ROCm/HIP/PyTorch/llama.cpp 常见错 | ✅ 通用，值得装 |
| `moat-cuda-to-rocm` | 给 CUDA 项目加 ROCm/HIP 后端 | 不适用（不改代码） |
| `flydsl-*`、`intellikit-*`、`tracelens-analysis-orchestrator` | 写/测 kernel、trace 分析 | 高级，时间富余再看 |

### 2) 底层开源工具（技能背后调用的东西）

| 项目 | 是什么 | W7900D 注意 |
|---|---|---|
| **AITER**（ROCm/aiter） | AMD 的 AI 算子库，**SGLang/vLLM 的默认 kernel backend**；attention/MoE/GEMM/量化 | 官方支持表：**W7900 (gfx1100) = Experimental**；但说明写“Experimental 不代表慢，往往比上游默认更快，**强烈建议装**”；多数 CK/ASM 是 CDNA 专属 |
| **GEAK**（AMD-AGI/GEAK） | agent 驱动的**自动调优**：Brain→Plan→Module→Report 自主循环，优化调度策略与 kernel | README 写 **AMD Instinct** 为主，W7900D 未确认 |
| **Magpie / TraceLens**（AMD-AGI） | profiling / trace 分析 | 通用性较强 |
| **AMD Quark**（amd/Quark） | 量化工具（PyTorch/ONNX PTQ） | 可用（需 torch ROCm） |
| **rocprofiler-compute / rocprofiler-systems** | GPU profiler（roofline、speed-of-light、内存） | 需 ROCm；版本匹配 |
| **Hyperloom**（AMD-AGI） | 吞吐优化 | Instinct only |
| **hk-dsl**（社区，MIT，非 AMD 官方） | **RDNA 专用** Python DSL，自动替换 SGLang/vLLM 的慢 kernel；**W7900D 是“tested”**，默认开 17 条引擎路线 | 需 ROCm 7.2+、torch 2.9+；SGLang 0.5.x / sglang-radeon 构建；**比赛统一镜像版本未知，勿盲装** |

## 三、社区实战经验（重点）

1. **RDNA3 的 SGLang 不是“配好的”** —— 社区 hk-dsl 实测：**W7900D 上 SGLang 的 decode GEMM 只用到 38–44% 的显存带宽**，说明有大量余量可挖（它给 W7900D 开了 17 条替换路线）。
2. **MoE 在 gfx1100 上有已知坑**：SGLang issue #30245 —— ROCm consumer RDNA3 上 `fused_moe_triton` 路径会让 MoE 模型跑不起来（server 能起，但 MoE 不可用）；需要非 fused 路径或等修复。**选 Qwen4-35B 前先确认它是 dense 还是 MoE**；若是 MoE，预留 fallback/wait patch。
3. **attention backend 用 `triton`**：W7900 类卡默认 flashinfer 不一定最合适；社区示例 launch 命令是 `--attention-backend triton --disable-cuda-graph`（hk-dsl 文档）；先在统一镜像上分别测。
4. **前缀缓存依然有效**：RDNA 上 RadixAttention 是纯软件层，可正常吃；同一来源的 prompt 前缀，TTFT 受益。
5. **Qwen3-TTS 案例**（AMD Dev Community）：48GB W7900D / ROCm 7.2.4 / SGLang-Omni，缓冲 400→600ms 把 >100ms 断音从 88 条降到 2 条 —— 说明**延迟 vs 体验的取舍要按场景调**，不要只看平均吞吐。
6. **“Experimental”的 AITER 值得先试**：官方说 RDNA 上“often ships faster kernels than upstream defaults, installing it is strongly recommended”。
7. **AITER 的 release 每周发**：版本对齐 ROCm；don’t guess，看 wheel 的 ROCm 版本。

## 四、给本次比赛的调优顺序（不做 kernel 的版本）

按“**先能跑 → 再压满 → 最后谈优化**”：

| # | 动作 | 怎么验 |
|---|---|---|
| 1 | 官方统一镜像 + 推荐模型（Qwen4-35B/DaisyRose-27B）量化，确认 **`/health` 200** | 冒烟 1 条 chat |
| 2 | **确认是 dense 还是 MoE**；MoE 先试 `--moe-backend` 非 fused 或 `--attention-backend triton` | 起得来 → 发请求 |
| 3 | **基准线**：`sglang.bench_serving` 跑 S1/S8/Smax（1/8/430 条） | 存 `bench/results_baseline.json` |
| 4 | **前缀缓存开/关**：同源赛事抽取模板做前缀 | TTFT p50/p95 对比 |
| 5 | **并发与显存**：`--mem-fraction-static`、`--max-running-requests`、`--chunked-prefill-size` 扫 3–5 组 | 吞吐/尾延迟曲线 |
| 6 | **量化对比**：官方给的两种精度，看 sgl-eval 掉点（掉 2 点扣 50%、5 点扣完） | 精度-吞吐帕累托 |
| 7 | （可选）装 AITER / hk-dsl；装前确认版本匹配、可一键关闭（`HK_DISABLE=1` / 换镜像 tag） | 收益 vs 风险 |
| 8 | 提交 issue/PR（文档、bench 脚本、bug 复现都算有效） | 加分 |

**别做的事**：不要改 kernel（时间不够）；不要把 Instinct 的调优参数照搬到 RDNA；不要在没做 baseline 前装 hk-dsl/AITER 并当成“必然更快”。

## 五、我们可以提前做的准备（待办）

- [ ] 在 `23_技能库/vendor/` 放 `amd-skills` 的**子集**（不要全装，避免 502 个又把技能目录撑爆）：`rocm-doctor`、`geak-workload-optimizer`、`magpie-kernel-evaluator`、`quark-torch-llm-ptq`、`rocprof-compute-*`
- [ ] 赛前读 `geak-workload-optimizer` 的 SKILL.md，确定它对 RDNA 的支持与入口
- [ ] 把 `bench/` 的 S1/S8/Smax 指标改成 W7900D 版本（430 条 → Smax）
- [ ] 赛期 D1 记录：ROCm version、SGLang version、模型 quant、flags —— 没有版本号的 benchmark 不可复现
- [ ] 关注赛事群 1/4–1/11 发的**统一镜像 digest 与推荐参数**

## 参考

- AMD W7900D 产品页：<https://www.amd.com/zh-cn/products/graphics/workstations/radeon-pro/w7900d.html>
- AMD Skills 仓库：<https://github.com/amd/skills>
- GEAK：<https://github.com/AMD-AGI/GEAK>
- AITER：<https://github.com/ROCm/aiter>
- hk-dsl：<https://pypi.org/project/hk-dsl/>
- SGLang issue #30245（gfx1100 MoE 已知问题）：<https://github.com/sgl-project/sglang/issues/30245>
- AMD 社区 W7900D Qwen3-TTS：<https://devcommunity.amd.com/t/streaming-qwen3-tts-on-a-radeon-pro-w7900d-how-much-should-a-player-buffer/11204>
