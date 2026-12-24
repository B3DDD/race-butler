#!/usr/bin/env bash
# 离线一键启动（在比赛 AMD 实例上跑；开赛拿到统一镜像/模型路径后按实际改这里）
set -euo pipefail

cd "$(dirname "$0")/.."
MODEL_PATH="${MODEL_PATH:-/models/qwen4-35b-awq}"
PORT="${PORT:-30000}"
MODEL_NAME="${MODEL_NAME:-qwen4-35b}"
BASE_URL="http://127.0.0.1:${PORT}/v1"
LOG="${LOG:-/tmp/sglang.log}"

echo "[1/3] 启动 SGLang …"
python -m sglang.launch_server \
  --model-path "$MODEL_PATH" \
  --host 0.0.0.0 --port "$PORT" \
  --mem-fraction-static 0.85 \
  > "$LOG" 2>&1 &
SERVER_PID=$!
echo "  pid=$SERVER_PID  日志：$LOG"

echo "[2/3] 等待 /health …"
for i in $(seq 1 120); do
  if curl -fsS "http://127.0.0.1:${PORT}/health" >/dev/null 2>&1; then
    echo "  服务就绪（${i} 次探测）"; break
  fi
  sleep 5
done
if ! curl -fsS "http://127.0.0.1:${PORT}/health" >/dev/null 2>&1; then
  echo "  ✗ 服务未就绪，查看 $LOG" >&2; exit 1
fi

echo "[3/3] 跑审单批处理 …"
python app/review.py --base-url "$BASE_URL" --model "$MODEL_NAME" \
  --data data/cases.jsonl --out reports/review.jsonl --concurrency 8

echo "完成：reports/review.jsonl + reports/summary.json"
