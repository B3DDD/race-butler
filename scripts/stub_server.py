# -*- coding: utf-8 -*-
"""仅用于本地验证 `app/review.py` 的「非 mock」代码路径：一个极小的 OpenAI 兼容桩服务。

⚠️ 这不是模型，也不是 SGLang：它只是把请求里的 response_format / messages 记下来，
   用正则把单证字段抽出来当 content 返回，用来验证我们的 HTTP 客户端、JSON 解析和并发逻辑。
   真正的 SGLang 需要 Linux/WSL + CUDA（本机 Windows 装 sglang 会卡在 flashinfer 的长路径/编译）。

启动：python scripts/stub_server.py   （监听 127.0.0.1:30001）
"""
from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.review import FIELD_NAMES, parse_fields_from_text  # noqa: E402

LOG = ROOT / "reports" / "stub_requests.jsonl"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # 静音
        pass

    def do_POST(self):
        if not self.path.endswith("/chat/completions"):
            self.send_response(404); self.end_headers(); return
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n))
        rf = body.get("response_format", {})
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({
                "model": body.get("model"),
                "response_format_type": rf.get("type"),
                "json_schema_name": (rf.get("json_schema") or {}).get("name"),
                "has_schema": bool((rf.get("json_schema") or {}).get("schema")),
            }, ensure_ascii=False) + "\n")
        text = body["messages"][-1]["content"]
        fields = parse_fields_from_text(text)
        content = json.dumps({k: fields.get(k, "") for k in FIELD_NAMES}, ensure_ascii=False)
        resp = {
            "id": "stub", "object": "chat.completion",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
        }
        data = json.dumps(resp, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 30001), Handler).serve_forever()
