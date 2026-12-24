# -*- coding: utf-8 -*-
"""SGLang 本机 smoke test（WSL 内跑）：/health → 一个 chat → 一个 JSON Schema 约束输出。"""
from __future__ import annotations

import json
import sys
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:30000"
MODEL = sys.argv[2] if len(sys.argv) > 2 else "Qwen/Qwen3-0.6B"


def post(path: str, payload: dict, timeout: int = 180) -> dict:
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


print("1) /health …")
with urllib.request.urlopen(BASE + "/health", timeout=10) as r:
    print("   health:", r.status)

print("2) plain chat …")
r = post("/v1/chat/completions", {
    "model": MODEL,
    "messages": [{"role": "user", "content": "用一句话介绍你自己。"}],
    "max_tokens": 128,
    "temperature": 0,
    "chat_template_kwargs": {"enable_thinking": False},
})
txt = r["choices"][0]["message"].get("content", "")
print("   content[:120]:", txt[:120].replace("\n", " "))

print("3) JSON Schema constrained …")
schema = {
    "type": "object",
    "properties": {"race_name": {"type": "string"}, "race_time": {"type": "string"}},
    "required": ["race_name", "race_time"],
    "additionalProperties": False,
}
r2 = post("/v1/chat/completions", {
    "model": MODEL,
    "messages": [{"role": "user", "content": "抽取字段：赛事名称：2026梅州马拉松；比赛时间：2026-12-27。"}],
    "max_tokens": 128,
    "temperature": 0,
    "chat_template_kwargs": {"enable_thinking": False},
    "response_format": {"type": "json_schema", "json_schema": {"name": "race", "strict": True, "schema": schema}},
})
c = r2["choices"][0]["message"].get("content", "")
print("   raw:", c[:200].replace("\n", " "))
try:
    obj = json.loads(c)
    print("   parsed OK:", obj)
except Exception as e:
    print("   JSON parse failed:", e)

print("SMOKE_DONE")
