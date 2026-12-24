# benchmark（方向二）说明

目标：证明“我们的应用负载在 SGLang 上更快”，而不是空泛跑分。四条线：

| # | 对比 | 开关 | 指标 | 期待 |
|---|---|---|---|---|
| 1 | **前缀缓存** | 开 / 关 RadixAttention | TTFT p50/p95、吞吐 | 固定审单规则前缀复用后 TTFT 明显降 |
| 2 | **调度参数** | max-running-requests、chunked-prefill-size | 吞吐 vs 尾延迟 | 找拐点，不写“越大越好” |
| 3 | **量化** | FP8 / AWQ | 吞吐 + 精度（sgl-eval 1000 题） | 保精度前提下的帕累托 |
| 4 | **结构化输出** | 约束解码 开 / 关 | 吞吐、失败率 | 量化代价并给出调参 |

跑法（服务端参数以你拿到的统一镜像 `--help` 为准）：

```bash
# 开：默认开启 radix cache
python bench/prefix_bench.py --base-url http://127.0.0.1:30000/v1 --model qwen4-35b --n 430 --concurrency 16 --tag radix_on
# 关：单独起一个关掉 cache 的服务实例（参数名以 --help 为准）
python bench/prefix_bench.py --base-url http://127.0.0.1:30000/v1 --model qwen4-35b --n 430 --concurrency 16 --tag radix_off
```

注意：

1. **先热服务**：跑之前先各打 2–3 个请求，避免把冷启动记进 TTFT；
2. **固定种子/温度 0**，同一批 `data/cases.jsonl`，只变开关；
3. 记录 `bench/results_<tag>.json`，并把 `wall_s`、TTFT p50/p95、吞吐填进 `docs/结果表.md`；
4. 方向二还要 **Dockerfile + 权重**，Dockerfile 的 `BASE_IMAGE` 必须写 digest（见 `deploy/Dockerfile`）；
5. 顺手交一个 issue/PR（文档纠错/benchmark 脚本/bug 复现都算），规则明确加分。

指标基线占位（**开赛实测后再填，当前为 illustrative**）：

| 指标 | radix_on | radix_off | 提升 |
|---|---|---|---|
| TTFT p50 (ms) | 待测 | 待测 | — |
| TTFT p95 (ms) | 待测 | 待测 | — |
| 吞吐 (req/s) | 待测 | 待测 | — |
| sgl-eval 精度 | 待测 | 待测 | — |

`prefix.txt` 是共用的长系统前缀（固定规则）；改它会影响缓存命中率，改完重测。
