"""只从本地 race-api 读取赛事快照，不在 BFF 中保存第二份赛事数据。"""

import os
from urllib.parse import quote

import httpx
from pydantic import BaseModel, ConfigDict, Field, StrictBool, ValidationError, field_validator

from app.dates import CalendarDate

DEFAULT_URL = "http://127.0.0.1:8101"


class RaceAPIUnavailable(Exception):
    """上游不可达，或无法提供可核验的赛事数据。"""


class Evidence(BaseModel):
    model_config = ConfigDict(extra="allow")
    source: str = Field(pattern=r"\S")
    as_of: str = Field(pattern=r"\S")
    simulated: StrictBool


class RaceCard(BaseModel):
    # 保留公告、资格等后续变更使用的可选字段。
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    race_id: str = Field(min_length=1)
    name: str | None = None
    race_date: CalendarDate | None = None
    city: str | None = None
    province: str | None = None
    distance: str | int | float | None = None
    grade: str | None = None
    entry_open: CalendarDate | None = None
    entry_close: CalendarDate | None = None
    draw_date: CalendarDate | None = None
    pickup_start: CalendarDate | None = None
    evidence: Evidence

    @field_validator("entry_open", "entry_close", "draw_date", "pickup_start", "race_date", mode="before")
    @classmethod
    def missing_date(cls, value):
        if isinstance(value, str) and value.strip().upper() in {"", "TBD"}:
            return None
        return value


async def race_http():
    """每个请求使用独立客户端，忽略系统代理，不跟随重定向。"""
    try:
        base = httpx.URL(os.environ.get("RACE_API_URL", DEFAULT_URL))
    except httpx.InvalidURL as exc:
        raise RaceAPIUnavailable from exc
    if base.scheme not in {"http", "https"} or base.host not in {"127.0.0.1", "localhost", "::1"}:
        raise RaceAPIUnavailable
    async with httpx.AsyncClient(base_url=base, timeout=5, trust_env=False) as client:
        yield client


async def _get(client: httpx.AsyncClient, path: str):
    try:
        response = await client.get(path)
        if response.status_code == 404 and path != "/races":
            return None
        response.raise_for_status()
        data = response.json()["data"]
        if data is None:
            raise RaceAPIUnavailable
        return data
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise RaceAPIUnavailable from exc


def _card(raw) -> RaceCard:
    try:
        return RaceCard.model_validate(raw)
    except ValidationError as exc:
        raise RaceAPIUnavailable from exc


async def fetch_race(client: httpx.AsyncClient, race_id: str) -> RaceCard | None:
    data = await _get(client, "/races/" + quote(race_id, safe=""))
    if data is None:
        return None
    card = _card(data)
    if card.race_id != race_id:
        raise RaceAPIUnavailable
    return card


async def fetch_catalog(client: httpx.AsyncClient) -> dict[str, RaceCard]:
    """一次取全量快照。搜索的 50 条上限不适用于导入校验和赛季读取。"""
    data = await _get(client, "/races")
    if not isinstance(data, list):
        raise RaceAPIUnavailable
    cards = [_card(item) for item in data]
    catalog = {card.race_id: card for card in cards}
    if len(catalog) != len(cards):
        raise RaceAPIUnavailable
    return catalog
