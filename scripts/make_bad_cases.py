# -*- coding: utf-8 -*-
"""造 3 份'有错'的单证，验证规则引擎真的会拦（不是永远全 ok）。

用法：python scripts/make_bad_cases.py  → data/cases_bad.jsonl
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
src = ROOT / "data" / "cases.jsonl"
rows = [json.loads(l) for l in src.read_text(encoding="utf-8").splitlines() if l.strip()]
bad = []

# 1) 总价翻倍 → 算术不一致（error）
r = json.loads(json.dumps(rows[0]))
r["text"] = r["text"].replace("总价：", "总价：", 1)
lines = r["text"].splitlines()
for i, line in enumerate(lines):
    if line.startswith("总价："):
        lines[i] = "总价：9999999.00"
r["text"] = "\n".join(lines)
bad.append(r)

# 2) 删掉 HS 行 → 缺字段 / HS 不合法
r = json.loads(json.dumps(rows[1]))
r["text"] = "\n".join(l for l in r["text"].splitlines() if not l.startswith("商品编号（HS）"))
bad.append(r)

# 3) 净重 > 毛重 → 重量错误
r = json.loads(json.dumps(rows[2]))
lines = r["text"].splitlines()
for i, line in enumerate(lines):
    if line.startswith("净重："):
        lines[i] = "净重：99999.99 千克"
r["text"] = "\n".join(lines)
bad.append(r)

out = ROOT / "data" / "cases_bad.jsonl"
out.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in bad) + "\n", encoding="utf-8")
print(f"生成 {len(bad)} 份坏样例 → {out}")
