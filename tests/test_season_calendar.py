from contextlib import aclosing

import httpx
import pytest

from app import db
from app.race_client import fetch_race, race_http

pytestmark = pytest.mark.anyio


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
