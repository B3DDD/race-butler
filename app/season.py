"""赛事卡和当前演示用户的赛季。"""

import asyncio
from collections import defaultdict
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.db import database
from app.errors import error_response
from app.profile import UserId
from app.race_client import RaceAPIUnavailable, RaceCard, fetch_catalog, fetch_race, race_http
from app.timeline import generate_tasks, upsert_tasks

router = APIRouter(prefix="/api")
RaceHTTP = Annotated[httpx.AsyncClient, Depends(race_http)]
Month = Annotated[str, Query(pattern=r"^([0-9]{4}-(0[1-9]|1[0-2]))?$")]
RaceId = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class SeasonImport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    race_ids: list[RaceId] = Field(min_length=1, max_length=20)


@router.get("/races")
async def search_races(
    http: RaceHTTP, q: str = "", month: Month = "", province: str = ""
) -> list[RaceCard]:
    catalog = await fetch_catalog(http)
    needle, region = q.strip().casefold(), province.strip()
    result = []
    for card in catalog.values():
        if month and (not card.race_date or card.race_date.isoformat()[:7] != month):
            continue
        if region and region not in (card.province or ""):
            continue
        if needle and not any(
            needle in (text or "").casefold() for text in (card.race_id, card.name, card.city)
        ):
            continue
        result.append(card)
        if len(result) == 50:
            break
    return result


@router.get("/races/{id}")
async def race_detail(id: str, http: RaceHTTP) -> RaceCard:
    card = await fetch_race(http, id)
    if card is None:
        raise HTTPException(404, "赛事不存在")
    return card


def _season_ids(conn, user_id: str) -> set[str]:
    rows = conn.execute("SELECT race_id FROM season_race WHERE user_id = ?", (user_id,))
    return {row["race_id"] for row in rows}


def _ordered_cards(ids: set[str], catalog: dict[str, RaceCard]) -> list[RaceCard]:
    if not ids.issubset(catalog):
        # 上游缺少此前已加入的赛事时，不把部分赛历伪装成完整结果。
        raise RaceAPIUnavailable
    return sorted(
        (catalog[race_id] for race_id in ids),
        key=lambda card: (card.race_date is None, card.race_date, card.race_id),
    )


def week_conflicts(cards: list[RaceCard]) -> list[dict]:
    weeks = defaultdict(list)
    for card in cards:
        if card.race_date:
            year, week, _ = card.race_date.isocalendar()
            weeks[f"{year:04d}-W{week:02d}"].append(card.race_id)
    return [{"week": week, "race_ids": ids} for week, ids in weeks.items() if len(ids) > 1]


def _add_races(user_id: str, ids: list[str], catalog: dict[str, RaceCard]) -> dict:
    # 只在本地读写时持有写锁。并发重试也能准确区分本次新增和已存在的 ID。
    with database(write=True) as conn:
        current = _season_ids(conn, user_id)
        added = [key for key in ids if key not in current]
        existing = [key for key in ids if key in current]
        cards = _ordered_cards(current.union(added), catalog)
        conn.executemany(
            """INSERT INTO season_race(user_id, race_id, added_at)
               VALUES (?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))""",
            [(user_id, race_id) for race_id in added],
        )
        # 与赛季关系一同提交。重复导入也能为升级前的赛季补齐任务。
        for race_id in ids:
            upsert_tasks(conn, generate_tasks(user_id, catalog[race_id]))
        return {"added": added, "existing": existing, "conflicts": week_conflicts(cards)}


@router.post("/season/races")
async def import_races(body: SeasonImport, user_id: UserId, http: RaceHTTP):
    ids = list(dict.fromkeys(body.race_ids))
    catalog = await fetch_catalog(http)
    missing = [race_id for race_id in ids if race_id not in catalog]
    if missing:
        return error_response(400, "validation_error", "本批包含未知赛事，未导入", missing=missing)
    return await asyncio.to_thread(_add_races, user_id, ids, catalog)


def _read_season(user_id: str, catalog: dict[str, RaceCard]) -> dict:
    with database() as conn:
        ids = _season_ids(conn, user_id)
    cards = _ordered_cards(ids, catalog)
    return {"races": cards, "conflicts": week_conflicts(cards)}


@router.get("/season")
async def get_season(user_id: UserId, http: RaceHTTP):
    catalog = await fetch_catalog(http)
    return await asyncio.to_thread(_read_season, user_id, catalog)
