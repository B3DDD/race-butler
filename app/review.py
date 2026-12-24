# -*- coding: utf-8 -*-
"""单证批量审核骨架：输入 cases.jsonl → （mock 抽取 | SGLang 抽取）→ 规则校验 → 输出 JSONL。

- `--mock`：用正则从文本抽字段，**离线可跑**，用于开发和回归（不代表模型质量）。
- 默认：调用本地 SGLang 的 OpenAI 兼容接口（`/v1/chat/completions`），要求 JSON Schema 输出。
- 校验规则（确定性代码，不经模型）：
    * 必填字段缺失；HS 编码格式；币制合法；
    * 数量 × 单价 ≈ 总价（1% 容差）；净重 ≤ 毛重。
- 输出每票：fields / issues / status（ok | needs_review | reject）。

用法：
  python app/review.py --mock --data data/cases.jsonl --out reports/review.jsonl
  python app/review.py --base-url http://127.0.0.1:30000/v1 --model qwen4-35b --out reports/review.jsonl
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED = ["报关单编号", "申报日期", "境内收发货人", "境外收发货人", "运输方式", "提运单号",
            "成交方式", "币制", "总价", "件数", "商品编号（HS）", "商品名称", "数量", "单价", "原产国"]

FIELD_NAMES = ["报关单编号", "申报日期", "境内收发货人", "境外收发货人", "运输方式", "提运单号", "集装箱号",
               "成交方式", "币制", "总价", "件数", "毛重", "净重", "商品编号（HS）", "商品名称", "规格型号",
               "数量", "单价", "原产国", "贸易国", "征免性质", "监管条件", "随附单证", "备注"]

HS_RE = re.compile(r"^\d{4}\.\d{2}\.\d{2,4}$")
CUR_RE = re.compile(r"(USD|EUR|JPY|HKD|CNY|人民币|美元|欧元|日元|港币)")


def num(s: str) -> float | None:
    m = re.search(r"-?\d[\d,]*\.?\d*", str(s or ""))
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", ""))
    except ValueError:
        return None


def parse_fields_from_text(text: str) -> dict[str, str]:
    """mock：把「键：值」逐行解析成字段（真实模型走 JSON Schema）。"""
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if "：" not in line:
            continue
        k, v = line.split("：", 1)
        k = k.lstrip("# ").strip()
        if k in FIELD_NAMES and k not in out:
            out[k] = v.strip()
    # 报关单编号在文本里是独立行
    for line in text.splitlines():
        if line.startswith("报关单编号："):
            out["报关单编号"] = line.split("：", 1)[1].strip()
            break
    return out


def check(fields: dict[str, str]) -> list[dict]:
    issues: list[dict] = []
    for k in REQUIRED:
        if not str(fields.get(k, "")).strip():
            issues.append({"code": "MISSING_FIELD", "severity": "error", "message": f"缺少必填字段：{k}"})
    hs = str(fields.get("商品编号（HS）", "")).strip()
    if hs and not HS_RE.match(hs):
        issues.append({"code": "BAD_HS", "severity": "error", "message": f"HS 编码格式不合法：{hs}"})
    cur = str(fields.get("币制", ""))
    if cur and not CUR_RE.search(cur):
        issues.append({"code": "BAD_CURRENCY", "severity": "warn", "message": f"币制不在白名单：{cur}"})

    total, qty, unit = num(fields.get("总价", "")), num(fields.get("数量", "")), num(fields.get("单价", ""))
    if total is not None and qty is not None and unit is not None and total > 0:
        calc = qty * unit
        if abs(calc - total) / total > 0.01:
            issues.append({"code": "ARITH", "severity": "error",
                           "message": f"数量×单价={calc:.2f}，与总价 {total:.2f} 不一致（>1%）"})

    gross, net = num(fields.get("毛重", "")), num(fields.get("净重", ""))
    if gross is not None and net is not None and net > gross:
        issues.append({"code": "WEIGHT", "severity": "error", "message": "净重大于毛重"})
    return issues


def status_of(issues: list[dict]) -> str:
    if any(i["severity"] == "error" for i in issues):
        return "reject"
    if issues:
        return "needs_review"
    return "ok"


def call_sglang(base_url: str, api_key: str, model: str, text: str, timeout: int = 120) -> dict[str, str]:
    """调用本地 SGLang（OpenAI 兼容）并用 JSON Schema 约束返回字段。"""
    schema = {
        "type": "object",
        "properties": {k: {"type": "string"} for k in FIELD_NAMES},
        "required": [],
        "additionalProperties": False,
    }
    payload = {
        "model": model,
        "temperature": 0,
        "max_tokens": 1200,
        "messages": [
            {"role": "system", "content": "你是关务单证抽取器。只从给定文本抽取字段，值逐字照抄，找不到就留空字符串；不要编造，不要解释。"},
            {"role": "user", "content": text},
        ],
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": "declaration_fields", "strict": True, "schema": schema}},
    }
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {api_key}"} if api_key else {})},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8"))
    content = data["choices"][0]["message"]["content"]
    parsed = json.loads(content)
    return {k: str(parsed.get(k, "")) for k in FIELD_NAMES}


def process_one(case: dict, args) -> dict:
    t0 = time.time()
    if args.mock:
        fields = parse_fields_from_text(case["text"])
        mode = "mock"
    else:
        fields = call_sglang(args.base_url, args.api_key, args.model, case["text"])
        mode = "sglang"
    issues = check(fields)
    return {
        "doc_id": case["doc_id"],
        "mode": mode,
        "status": status_of(issues),
        "fields": fields,
        "issues": issues,
        "latency_ms": round((time.time() - t0) * 1000, 1),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "cases.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "reports" / "review.jsonl"))
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--base-url", default="http://127.0.0.1:30000/v1")
    ap.add_argument("--api-key", default="")
    ap.add_argument("--model", default="qwen4-35b")
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    cases = [json.loads(l) for l in Path(args.data).read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.limit:
        cases = cases[: args.limit]
    rows: list[dict] = []
    if args.mock or args.concurrency <= 1:
        rows = [process_one(c, args) for c in cases]
    else:
        with cf.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
            rows = list(ex.map(lambda c: process_one(c, args), cases))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    from collections import Counter
    status = Counter(r["status"] for r in rows)
    issue_codes = Counter(i["code"] for r in rows for i in r["issues"])
    field_ok = 0
    for c, r in zip(cases, rows):
        exp = c.get("expected_fields") or {}
        if exp and all(str(r["fields"].get(k, "")).strip() == str(v).strip() for k, v in exp.items()):
            field_ok += 1
    summary = {
        "n": len(rows), "mode": "mock" if args.mock else ("stub" if args.model == "stub" else "sglang"),
        "status": dict(status), "issue_codes": dict(issue_codes),
        "field_exact_match": f"{field_ok}/{len(rows)}",
        "avg_latency_ms": round(sum(r["latency_ms"] for r in rows) / len(rows), 1) if rows else 0,
    }
    (out.parent / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
