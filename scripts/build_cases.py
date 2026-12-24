# -*- coding: utf-8 -*-
"""从 P1 的合成单证与事实表生成参赛用的 60 份单证案例（cases.jsonl）。

- 输入：19_项目实战/P1_RAG知识库Agent/data/synth/*.md + facts.csv
- 输出：27_SGLang黑客松/data/cases.jsonl
- 只读 P1 的合成数据（非真实客户单证）；expected 只用于评测，不进入模型提示词。
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parent
P1 = WS / "19_项目实战" / "P1_RAG知识库Agent"
DATA = ROOT / "data"

FIELDS = ["报关单编号", "申报日期", "境内收发货人", "境外收发货人", "运输方式", "提运单号", "集装箱号",
          "成交方式", "币制", "总价", "件数", "毛重", "净重", "商品编号（HS）", "商品名称", "规格型号",
          "数量", "单价", "原产国", "贸易国", "征免性质", "监管条件", "随附单证", "备注"]


def main() -> None:
    facts = {}
    with (P1 / "data" / "facts.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            facts[row["doc_id"]] = row
    synth = P1 / "data" / "synth"
    cases = []
    for md in sorted(synth.glob("*.md")):
        doc_id = md.stem
        if doc_id not in facts:
            continue
        f = facts[doc_id]
        cases.append({
            "doc_id": doc_id,
            "text": md.read_text(encoding="utf-8"),
            "expected_fields": {k: f[k] for k in FIELDS if k in f},
        })
    DATA.mkdir(parents=True, exist_ok=True)
    out = DATA / "cases.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for c in cases:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"生成 {len(cases)} 份 → {out}")


if __name__ == "__main__":
    main()
