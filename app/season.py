"""赛事卡和当前演示用户的赛季。"""

from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query

from app.race_client import RaceCard, fetch_catalog, fetch_race, race_http

router = APIRouter(prefix="/api")
RaceHTTP = Annotated[httpx.AsyncClient, Depends(race_http)]
Month = Annotated[str, Query(pattern=r"^([0-9]{4}-(0[1-9]|1[0-2]))?$")]


@router.get("/races")
async def search_races(http: RaceHTTP, q: str = "", month: Month = "", province: str = "") -> list[RaceCard]:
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
