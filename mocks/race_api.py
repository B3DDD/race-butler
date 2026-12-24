"""本地只读 race-api，提供同一份合成快照的列表与详情。"""

import json
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException

app = FastAPI(docs_url=None, redoc_url=None)
SEED_DIR = Path(__file__).with_name("seed")
SEED = json.loads((SEED_DIR / "manifest.json").read_text(encoding="utf-8"))["seed"]
RACES = {}
for row in json.loads((SEED_DIR / "races.json").read_text(encoding="utf-8")):
    race_id = row["race_id"]
    RACES[race_id] = {
        **row, "id": race_id,
        "evidence": {
            "source": f"sim://race/{SEED}/{race_id}",
            "as_of": "2026-12-24T00:00:00+08:00",
            "simulated": True,
        },
    }


def snapshot(data):
    cards = data if isinstance(data, list) else [data]
    return {
        "request_id": uuid4().hex,
        "data": data,
        "evidence": [card["evidence"] for card in cards],
        "meta": {"service": "race-api", "schema_version": "0.1.0", "seed": SEED},
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/races")
def races():
    return snapshot(list(RACES.values()))


@app.get("/races/{race_id}")
def race(race_id: str):
    if race_id not in RACES:
        raise HTTPException(404, "赛事不存在")
    return snapshot(RACES[race_id])
