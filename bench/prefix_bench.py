# -*- coding: utf-8 -*-
"""方向二压测脚本：固定前缀（系统提示 + 单证规则）复用，对比 RadixAttention 开/关。

用法：
  python bench/prefix_bench.py --base-url http://127.0.0.1:30000/v1 --model qwen4-35b --n 60 --concurrency 16 --tag "radix_on"
  python bench/prefix_bench.py ... --tag "radix_off"

对比方式（服务端开关，不是本脚本）：
  # RadixAttention 默认开启
  python -m sglang.launch_server --model-path ... --port 30000
  # 关闭前缀缓存（参数名以你版本 --help 为准，旧版是 --disable-radix-cache）
  python -m sglang.launch_server --model-path ... --port 30000 --disable-radix-cache

输出：bench/results_<tag>.json（TTFT / 总延迟 p50/p95、吞吐、输出 token 估算）
指标口径：TTFT = 首个 delta chunk 到达时间；吞吐 = 完成请求数 / 墙钟时间。
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PREFIX_PATH = ROOT / "bench" / "prefix.txt"
DEFAULT_PREFIX = (
    "你是资深关务审单专家。按下面规则逐票审核：1) 商品编号（HS）必须为 4.2.4 位数字格式；"
    "2) 总价应等于数量×单价（允许 1% 容差）；3) 净重不得超过毛重；4) 币制只允许 USD/EUR/JPY/HKD/CNY；"
    "5) 缺失字段必须标记。输出只允许 JSON：{\"status\":\"ok|needs_review|reject\",\"issues\":[...]}。"
    "不要编造任何字段，不要输出解释。\n"
)


def read_cases(n: int) -> list[str]:
    path = ROOT / "data" / "cases.jsonl"
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [r["text"] for r in rows[: max(1, n)]]


def one_request(base_url: str, model: str, prefix: str, user_text: str, timeout: int = 180) -> dict:
    """流式请求，返回 ttft / total / chunks。"""
    payload = {
        "model": model,
        "temperature": 0,
        "max_tokens": 64,
        "stream": True,
        "messages": [
            {"role": "system", "content": prefix},
            {"role": "user", "content": user_text},
        ],
    }
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    t_first = None
    chunks = 0
    with urllib.request.urlopen(req, timeout=timeout) as r:
        for raw in r:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                obj = json.loads(data)
            except json.JSONDecodeError:
                continue
            delta = (obj.get("choices") or [{}])[0].get("delta") or {}
            if delta.get("content"):
                if t_first is None:
                    t_first = time.perf_counter()
                chunks += 1
    t_end = time.perf_counter()
    return {
        "ttft_ms": round(((t_first or t_end) - t0) * 1000, 1),
        "total_ms": round((t_end - t0) * 1000, 1),
        "chunks": chunks,
    }


def pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    k = min(len(s) - 1, max(0, int(round((len(s) - 1) * p))))
    return s[k]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:30000/v1")
    ap.add_argument("--model", default="qwen4-35b")
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--concurrency", type=int, default=16)
    ap.add_argument("--tag", default="run")
    ap.add_argument("--prefix-file", default=str(PREFIX_PATH))
    ap.add_argument("--max-tokens", type=int, default=64)
    args = ap.parse_args()

    prefix = Path(args.prefix_file).read_text(encoding="utf-8") if Path(args.prefix_file).exists() else DEFAULT_PREFIX
    texts = read_cases(args.n)
    jobs = [(prefix, t) for t in texts[: args.n]]

    wall0 = time.perf_counter()
    results: list[dict] = []
    with cf.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futs = [ex.submit(one_request, args.base_url, args.model, p, t) for p, t in jobs]
        for f in cf.as_completed(futs):
            try:
                results.append(f.result())
            except Exception as e:  # noqa: BLE001
                results.append({"error": str(e)[:200], "ttft_ms": 0, "total_ms": 0, "chunks": 0})
    wall = time.perf_counter() - wall0

    ok = [r for r in results if "error" not in r]
    ttft = [r["ttft_ms"] for r in ok]
    total = [r["total_ms"] for r in ok]
    summary = {
        "tag": args.tag, "n": len(results), "ok": len(ok), "concurrency": args.concurrency,
        "wall_s": round(wall, 2), "throughput_rps": round(len(ok) / wall, 2) if wall else 0,
        "ttft_ms": {"avg": round(statistics.mean(ttft), 1) if ttft else 0, "p50": round(pct(ttft, 0.5), 1),
                    "p95": round(pct(ttft, 0.95), 1), "min": round(min(ttft), 1) if ttft else 0},
        "total_ms": {"avg": round(statistics.mean(total), 1) if total else 0, "p50": round(pct(total, 0.5), 1),
                     "p95": round(pct(total, 0.95), 1)},
        "prefix_chars": len(prefix), "errors": sum(1 for r in results if "error" in r),
    }
    out = ROOT / "bench" / f"results_{args.tag}.json"
    out.write_text(json.dumps({"summary": summary, "runs": results[:5]}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"→ {out}")


if __name__ == "__main__":
    main()
