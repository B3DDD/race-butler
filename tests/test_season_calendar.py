import asyncio
import hashlib
import json
import sqlite3
from contextlib import aclosing

import httpx
import pytest

from app import db
from app.butler_api import app
from app.race_client import fetch_catalog, fetch_race, race_http
from mocks import race_api
from scripts.gen_mock_seed import generate

pytestmark = pytest.mark.anyio
ZHOU = {"X-Demo-User": "u01"}
LING = {"X-Demo-User": "u02"}
SEASON = [
    "run-2027-ningbo", "run-2027-xiamen", "run-2027-suzhou",
    "run-2027-wuxi", "run-2027-nanjing", "run-2027-hangzhou",
    "run-2027-shanghai", "run-2027-qingdao", "run-2027-chengdu",
]


def test_season_schema(db_path):
    db.init_db()
    with db.database(write=True) as conn:
        conn.execute("INSERT INTO season_race VALUES ('u01', 'race-1', '2026-12-24')")
    db.ensure_schema()
    with db.database() as conn:
        columns = conn.execute("PRAGMA table_info(season_race)")
        assert [(c["name"], c["pk"]) for c in columns] == [
            ("user_id", 1), ("race_id", 2), ("added_at", 0)
        ]
        assert conn.execute("SELECT COUNT(*) FROM season_race").fetchone()[0] == 1


async def test_race_client_stub():
    race_id = "run-2026-hangzhou"
    evidence = {"source": "sim://race/hz", "as_of": "2026-12-24", "simulated": True}

    def stub(request):
        assert request.url.path == f"/races/{race_id}"
        return httpx.Response(200, json={"data": {"race_id": race_id, "evidence": evidence}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(stub), base_url="http://stub") as http:
        card = await fetch_race(http, race_id)
    assert card.race_id == race_id
    assert card.evidence.model_dump() == evidence


@pytest.mark.parametrize("url", [None, "http://localhost:18101"])
async def test_client_configuration(monkeypatch, url):
    monkeypatch.delenv("RACE_API_URL", raising=False)
    if url:
        monkeypatch.setenv("RACE_API_URL", url)
    async with aclosing(race_http()) as clients:
        http = await anext(clients)
        assert str(http.base_url).rstrip("/") == (url or "http://127.0.0.1:8101")
        assert max(http.timeout.as_dict().values()) <= 5
        assert not http.trust_env and not http.follow_redirects
    assert http.is_closed


def test_reproducible_seed(tmp_path):
    generate(tmp_path)
    for filename in ("manifest.json", "races.json"):
        assert (tmp_path / filename).read_bytes() == (race_api.SEED_DIR / filename).read_bytes()
    manifest = json.loads((tmp_path / "manifest.json").read_bytes())
    data = (tmp_path / "races.json").read_bytes()
    assert manifest["sha256"]["races.json"] == hashlib.sha256(data).hexdigest()
    assert len(race_api.RACES) == len(json.loads(data))


@pytest.fixture
async def upstream():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=race_api.app), base_url="http://127.0.0.1:8101"
    ) as http:
        yield http


async def test_mock_snapshot(upstream):
    assert (await upstream.get("/health")).status_code == 200
    snapshot = (await upstream.get("/races")).json()
    assert snapshot["request_id"] and snapshot["meta"]["service"] == "race-api"
    assert snapshot["evidence"] == [row["evidence"] for row in snapshot["data"]]
    catalog = await fetch_catalog(upstream)
    assert len(catalog) >= 9
    for race_id, card in catalog.items():
        assert card.evidence.simulated is True
        assert await fetch_race(upstream, race_id) == card


@pytest.fixture
async def bff(client, upstream, monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, race_http, lambda: upstream)
    return client


async def test_race_detail(bff):
    race_id = "run-2026-hangzhou"
    result = await bff.get(f"/api/races/{race_id}", headers=ZHOU)
    assert result.status_code == 200
    card = result.json()
    assert card["race_id"] == race_id and card["city"] == "杭州"
    assert card["evidence"] == race_api.RACES[race_id]["evidence"]
    assert {"source", "as_of", "simulated"} <= card["evidence"].keys()
    assert card["evidence"]["simulated"] is True


@pytest.mark.parametrize(("params", "ids"), [
    ({"q": "杭州"}, ["run-2026-hangzhou", "run-2027-hangzhou"]),
    ({"month": "2027-03", "province": "江苏", "q": "半程"}, ["run-2027-suzhou", "run-2027-nanjing"]),
    ({"q": "WUXI", "month": ""}, ["run-2027-wuxi"]),
    ({"month": "2027-03", "province": "浙江"}, []),
])
async def test_search(bff, params, ids):
    response = await bff.get("/api/races", params=params, headers=ZHOU)
    assert response.status_code == 200
    assert [card["race_id"] for card in response.json()] == ids
    for card in response.json():
        assert card["evidence"] == race_api.RACES[card["race_id"]]["evidence"]


async def test_search_limit_after_filtering(bff, monkeypatch):
    source = race_api.RACES["run-2026-hangzhou"]
    many = {str(i): dict(source, id=str(i), race_id=str(i), name=f"模拟赛事{i}") for i in range(60)}
    monkeypatch.setattr(race_api, "RACES", many)
    assert len((await bff.get("/api/races", headers=ZHOU)).json()) == 50
    last, = (await bff.get("/api/races?q=赛事59", headers=ZHOU)).json()
    assert last["race_id"] == "59"


@pytest.mark.parametrize("month", ["2027-13", "2027-00", "27-03", "2027-3"])
async def test_invalid_month(bff, month):
    result = await bff.get("/api/races", params={"month": month}, headers=ZHOU)
    assert result.status_code == 400
    assert "month" in result.json()["error"]["fields"]


async def add(client, ids, headers=ZHOU):
    return await client.post("/api/season/races", headers=headers, json={"race_ids": ids})


def stored_rows():
    with db.database() as conn:
        rows = conn.execute("SELECT * FROM season_race ORDER BY user_id, race_id")
        return [tuple(row) for row in rows]


async def test_import_nine_and_retry(bff):
    first = await add(bff, SEASON)
    assert first.status_code == 200
    assert first.json()["added"] == SEASON and first.json()["existing"] == []
    original = stored_rows()
    assert len(original) == 9 and all(row[2] for row in original)
    repeat = (await add(bff, SEASON)).json()
    assert repeat["added"] == [] and repeat["existing"] == SEASON
    assert stored_rows() == original


async def test_missing_rejects_whole_batch(bff):
    (await add(bff, SEASON[:1])).raise_for_status()
    original = stored_rows()
    response = await add(bff, [*SEASON[:3], "not-a-race", "absent", "not-a-race"])
    assert response.status_code == 400
    assert response.json()["error"]["missing"] == ["not-a-race", "absent"]
    assert stored_rows() == original


@pytest.mark.parametrize("ids", [[], SEASON * 2 + SEASON[:3], [""], ["  "], [1], "x", None])
async def test_invalid_batch(bff, ids):
    response = await add(bff, ids)
    assert response.status_code == 400
    assert "race_ids" in response.json()["error"]["fields"]
    assert stored_rows() == []


async def test_batch_limit_and_duplicates(bff, monkeypatch):
    source = race_api.RACES[SEASON[0]]
    cards = {str(i): dict(source, id=str(i), race_id=str(i)) for i in range(20)}
    monkeypatch.setattr(race_api, "RACES", cards)
    assert (await add(bff, ["0", "0"])).json()["added"] == ["0"]
    result = (await add(bff, list(cards))).json()
    assert result["existing"] == ["0"] and result["added"] == list(cards)[1:]
    assert len(stored_rows()) == 20


async def test_concurrent_import(bff):
    results = await asyncio.gather(add(bff, SEASON), add(bff, SEASON))
    assert sorted(len(r.json()["added"]) for r in results) == [0, 9]
    assert sorted(len(r.json()["existing"]) for r in results) == [0, 9]
    assert len(stored_rows()) == 9


async def test_database_failure_rolls_back_batch(bff):
    with db.database(write=True) as conn:
        conn.execute("""
            CREATE TRIGGER fail_second BEFORE INSERT ON season_race
            WHEN NEW.race_id = 'run-2027-xiamen'
            BEGIN SELECT RAISE(ABORT, '模拟第二条写入失败'); END
        """)
    with pytest.raises(sqlite3.IntegrityError):
        await add(bff, SEASON)
    assert stored_rows() == []


async def read_season(client, headers=ZHOU):
    response = await client.get("/api/season", headers=headers)
    response.raise_for_status()
    return response.json()


async def test_season_sorted_and_isolated(bff):
    (await add(bff, SEASON[::-1])).raise_for_status()
    db.init_db()
    assert await read_season(bff, LING) == {"races": [], "conflicts": []}
    (await add(bff, SEASON[:1], LING)).raise_for_status()
    races = (await read_season(bff))["races"]
    assert [card["race_id"] for card in races] == SEASON
    assert (await read_season(bff, LING))["races"] == races[:1]
    for card in races:
        assert card["evidence"] == race_api.RACES[card["race_id"]]["evidence"]


async def test_cannot_supply_another_owner(bff):
    response = await bff.post("/api/season/races", headers=LING,
                              json={"race_ids": SEASON, "user_id": "u01"})
    assert response.status_code == 400
    assert not stored_rows()
    (await add(bff, SEASON[:1])).raise_for_status()
    assert (await bff.get("/api/season?user_id=u01", headers=LING)).json()["races"] == []


async def test_season_reads_latest_evidence(bff, monkeypatch):
    race_id = SEASON[0]
    (await add(bff, [race_id])).raise_for_status()
    source = race_api.RACES[race_id]
    new_evidence = dict(source["evidence"], as_of="2027-01-02", version=2)
    updated = dict(source, name="演示赛事改名", evidence=new_evidence)
    monkeypatch.setitem(race_api.RACES, race_id, updated)
    card, = (await read_season(bff))["races"]
    assert card["name"] == updated["name"] and card["evidence"] == new_evidence


async def test_weekend_conflict_across_imports(bff):
    # 周日先导入，后加入周六和下一周的周六。
    assert (await add(bff, [SEASON[3]])).json()["conflicts"] == []
    response = await add(bff, [SEASON[4], SEASON[2]])
    expected = [{"week": "2027-W10", "race_ids": ["run-2027-suzhou", "run-2027-wuxi"]}]
    assert response.json()["conflicts"] == expected
    assert (await read_season(bff))["conflicts"] == expected
    assert (await add(bff, [SEASON[3]])).json()["conflicts"] == expected


async def test_next_saturday_is_not_a_conflict(bff):
    result = await add(bff, ["run-2027-wuxi", "run-2027-nanjing"])
    assert result.json()["conflicts"] == []
    assert (await read_season(bff))["conflicts"] == []


async def test_iso_week_year_and_date_changes(bff, monkeypatch):
    # 1 月 3 日仍属于上个 ISO 年，1 月 4 日（周一）开启新一周。
    for race_id, day in zip(SEASON, ["2026-12-31", "2027-01-03", "2027-01-04"]):
        monkeypatch.setitem(race_api.RACES[race_id], "race_date", day)
    result = await add(bff, SEASON[:3])
    assert result.json()["conflicts"] == [{"week": "2026-W53", "race_ids": SEASON[:2]}]
    monkeypatch.setitem(race_api.RACES[SEASON[1]], "race_date", "2027-01-05")
    assert (await read_season(bff))["conflicts"] == [
        {"week": "2027-W01", "race_ids": [SEASON[2], SEASON[1]]}
    ]


ENDPOINTS = [
    ("GET", "/api/races"), ("GET", f"/api/races/{SEASON[0]}"),
    ("POST", "/api/season/races"), ("GET", "/api/season"),
]


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
async def test_identity_before_upstream(client, monkeypatch, method, path):
    def no_request():
        pytest.fail("身份校验失败时不应请求赛事服务")

    monkeypatch.setitem(app.dependency_overrides, race_http, no_request)
    response = await client.request(method, path)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


async def test_unknown_race(bff):
    response = await bff.get("/api/races/not-a-race", headers=ZHOU)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
async def test_upstream_timeout(client, monkeypatch, method, path):
    def timeout(request):
        raise httpx.ReadTimeout("内部连接超时", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(timeout), base_url="http://stub") as http:
        monkeypatch.setitem(app.dependency_overrides, race_http, lambda: http)
        body = {"race_ids": SEASON} if method == "POST" else None
        response = await client.request(method, path, headers=ZHOU, json=body)
    assert response.status_code == 503
    assert "race-api" in response.json()["error"]["message"]
    assert "内部连接" not in response.text
    assert response.headers["X-Request-ID"]
    assert stored_rows() == []


@pytest.mark.parametrize("reply", [
    httpx.Response(500), httpx.Response(200, content=b"?"),
    httpx.Response(200, json={"data": None}),
    httpx.Response(200, json={"data": [{"race_id": "no-evidence"}]}),
])
async def test_invalid_upstream_does_not_look_like_missing(client, monkeypatch, reply):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: reply), base_url="http://stub"
    ) as http:
        monkeypatch.setitem(app.dependency_overrides, race_http, lambda: http)
        response = await add(client, SEASON)
    assert response.status_code == 503
    assert response.json()["error"]["missing"] == []
    assert stored_rows() == []


async def test_incomplete_catalog_does_not_drop_saved_races(bff, monkeypatch):
    (await add(bff, SEASON[:2])).raise_for_status()
    original = stored_rows()
    monkeypatch.delitem(race_api.RACES, SEASON[0])
    assert (await bff.get("/api/season", headers=ZHOU)).status_code == 503
    assert (await add(bff, SEASON[2:])).status_code == 503
    assert stored_rows() == original


async def test_only_local_race_api(client, monkeypatch):
    monkeypatch.setenv("RACE_API_URL", "https://example.invalid")
    response = await client.get("/api/races", headers=ZHOU)
    assert response.status_code == 503


async def test_missing_entry_close_is_null_everywhere(bff):
    race_id = SEASON[0]
    original = race_api.RACES[race_id]
    assert "entry_close" not in original
    detail = (await bff.get(f"/api/races/{race_id}", headers=ZHOU)).json()
    search, = (await bff.get("/api/races?q=宁波", headers=ZHOU)).json()
    (await add(bff, [race_id])).raise_for_status()
    saved, = (await read_season(bff))["races"]
    for card in (detail, search, saved):
        assert card["entry_close"] is None
        assert card["evidence"] == original["evidence"]


async def test_undated_races_sort_last_without_conflicts(bff, monkeypatch):
    for key in SEASON[:2]:
        monkeypatch.delitem(race_api.RACES[key], "race_date")
    (await add(bff, SEASON[:3])).raise_for_status()
    season = await read_season(bff)
    assert [card["race_date"] for card in season["races"]] == ["2027-03-13", None, None]
    assert season["conflicts"] == []
    assert (await bff.get("/api/races?month=2027-01", headers=ZHOU)).json() == []
