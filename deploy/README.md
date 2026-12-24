# deploy 说明

**两个用途**：

1. **主线（方向一）**：比赛 AMD 实例上 `deploy/start.sh` 一键起本地 SGLang + 跑批处理；**不联网、不调用外部 API**。
2. **方向二（可选）**：`deploy/Dockerfile` 基于官方统一镜像构建——开赛通知会给出镜像和 **digest**，必须写进 `FROM`；权重不在仓库里，放 `/models`。

## 开赛当天要改的三处

| 占位 | 改成 |
|---|---|
| `MODEL_PATH=/models/qwen4-35b-awq` | 实际下载的模型目录（魔搭下载/量化后） |
| `FROM lmsysorg/sglang:latest` | 官方统一镜像 `@sha256:<digest>` |
| `start.sh` 里的启动参数 | 镜像/群里给出的 AMD 推荐参数（`--mem-fraction-static` 等） |

## 离线自检清单（提交前）

- [ ] 断网后 `start.sh` 仍能起来（依赖全在镜像里，无 `pip install`、无外网下载）
- [ ] 服务 `/health` 返回 200，模型返回 JSON 可解析
- [ ] `reports/review.jsonl` 有 60 行，`summary.json` 有统计
- [ ] 代码 push 远端 + 权重备份到实例外（1/15 24:00 清空）
- [ ] `docs/说明文档.md` 里有一键启动命令与依赖说明

## 本地（Windows，无 AMD 卡）只能验证什么

- `--mock` 模式：`python app/review.py --mock` —— 验证字段解析、规则、汇总逻辑；
- 真模型推理只能在比赛实例（或任何 CUDA/ROCm 机器）上验证（4060 8GB 可跑 1.7B/4B 做接口联调，但不是 35B）。
