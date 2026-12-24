import socket
import sys
from datetime import date, datetime, timezone

import httpx
import pytest

from app import dates, db
from app.butler_api import app
from app.seed import seed_demo

pytestmark = pytest.mark.anyio

ZHOU = {"X-Demo-User": "u01"}
LING = {"X-Demo-User": "u02"}
PROFILE = {"display_name": "小周", "home_city": "上海"}
MEDICAL = {"type": "medical", "issued_at": "2026-12-01", "valid_until": "2027-06-01"}


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "butler.db"
    monkeypatch.setattr(db, "DB_PATH", path)
    return path


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(db_path):
    async with app.router.lifespan_context(app), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1:8000", trust_env=False
    ) as http:
        yield http


async def test_health(client, db_path):
    assert (await client.get("/healthz")).status_code == 200
    assert db_path.is_file()


def test_init_db(db_path):
    db.init_db()
    db.init_db()
    with db.database() as conn:
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        assert {"profile", "document", "audit_log"} <= {row[0] for row in tables}
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_seed_is_repeatable(db_path):
    seed_demo()
    seed_demo()
    with db.database(write=True) as conn:
        assert dict(conn.execute("SELECT user_id, display_name FROM profile")) == {
            "u01": "小周", "u02": "阿玲", "u03": "老吴", "u04": "小雅", "u05": "大鹏"
        }
        assert conn.execute("SELECT COUNT(*) FROM document").fetchone()[0] == 10
        conn.execute("UPDATE profile SET home_city = '宁波' WHERE user_id = 'u02'")
        conn.execute("DELETE FROM document WHERE user_id = 'u02'")
    seed_demo()
    with db.database() as conn:
        row = conn.execute("SELECT home_city FROM profile WHERE user_id = 'u02'").fetchone()
        assert row[0] == "宁波"
        assert not conn.execute("SELECT 1 FROM document WHERE user_id = 'u02'").fetchone()


async def test_profile_round_trip(client):
    response = await client.put("/api/profile", headers=ZHOU, json=PROFILE)
    assert response.status_code == 200
    saved = (await client.get("/api/profile", headers=ZHOU)).json()
    assert PROFILE.items() <= saved["profile"].items()
    assert saved["profile"]["simulated"] is True
    assert saved["documents"] == []
    updated = dict(PROFILE, home_city="杭州", emergency_contact="演示联系人")
    assert (await client.put("/api/profile", headers=ZHOU, json=updated)).status_code == 200
    assert updated.items() <= (await client.get("/api/profile", headers=ZHOU)).json()["profile"].items()


@pytest.mark.parametrize("field", ["display_name", "home_city"])
@pytest.mark.parametrize("value", [None, "  ", 42])
async def test_profile_required_fields(client, field, value):
    body = PROFILE.copy()
    if value is None:
        del body[field]
    else:
        body[field] = value
    response = await client.put("/api/profile", headers=ZHOU, json=body)
    assert response.status_code == 400
    assert field in response.json()["error"]["fields"]
    assert (await client.get("/api/profile", headers=ZHOU)).status_code == 404


@pytest.fixture
async def runner(client):
    assert (await client.put("/api/profile", headers=ZHOU, json=PROFILE)).status_code == 200
    return client


@pytest.mark.parametrize("body", [
    MEDICAL,
    {"type": "insurance", "valid_until": "2028-02-29"},
    {"type": "certificate", "title": "全马成绩", "valid_until": "2028-08-01",
     "detail": {"distance": "full", "finish_date": "2026-08-01", "notes": ["演示", 1]}},
])
async def test_document_round_trip(runner, body):
    response = await runner.post("/api/documents", headers=ZHOU, json=body)
    assert response.status_code == 201
    doc = response.json()
    assert {k: doc[k] for k in body} == body
    assert doc["simulated"] is True
    assert doc["issued_at"] == body.get("issued_at")
    assert "detail_json" not in doc
    assert (await runner.get("/api/documents", headers=ZHOU)).json() == [doc]
    assert (await runner.get("/api/profile", headers=ZHOU)).json()["documents"] == [doc]
    deleted = await runner.delete(f"/api/documents/{doc['id']}", headers=ZHOU)
    assert deleted.status_code == 204 and not deleted.content
    assert (await runner.get("/api/documents", headers=ZHOU)).json() == []


@pytest.mark.parametrize(("body", "field"), [
    (dict(MEDICAL, type="passport"), "type"),
    ({"type": "medical"}, "valid_until"),
    (dict(MEDICAL, valid_until="2027-02-29"), "valid_until"),
    (dict(MEDICAL, valid_until="2026-11-30"), "valid_until"),
    (dict(MEDICAL, issued_at="2026-12-01T00:00:00Z"), "issued_at"),
    (dict(MEDICAL, issued_at="20261201"), "issued_at"),
    (dict(MEDICAL, issued_at=0), "issued_at"),
    (dict(MEDICAL, detail=["原件"]), "detail"),
    (dict(MEDICAL, attachment="原件"), "attachment"),
])
async def test_document_validation(runner, body, field):
    response = await runner.post("/api/documents", headers=ZHOU, json=body)
    assert response.status_code == 400
    assert field in response.json()["error"]["fields"]
    assert (await runner.get("/api/documents", headers=ZHOU)).json() == []


@pytest.mark.parametrize(("method", "path"), [
    ("GET", "/api/profile"), ("PUT", "/api/profile"),
    ("GET", "/api/profile/export"), ("DELETE", "/api/profile"),
    ("GET", "/api/documents"), ("POST", "/api/documents"),
    ("GET", "/api/documents/1"), ("DELETE", "/api/documents/1"),
])
async def test_identity_required(client, method, path):
    for headers in ({}, {"X-Demo-User": "u06"}, [*ZHOU.items(), *LING.items()]):
        assert (await client.request(method, path, headers=headers)).status_code == 401


async def test_user_isolation(runner):
    body = {"display_name": "阿玲", "home_city": "杭州"}
    (await runner.put("/api/profile", headers=LING, json=body)).raise_for_status()
    doc = (await runner.post("/api/documents", headers=ZHOU, json=MEDICAL)).json()
    path = f"/api/documents/{doc['id']}"
    assert (await runner.get("/api/documents?user_id=u01", headers=LING)).json() == []
    assert (await runner.get("/api/profile", headers=LING)).json()["documents"] == []
    for method in ["GET", "DELETE"]:
        denied = await runner.request(method, path, headers=LING)
        absent = await runner.request(method, "/api/documents/999", headers=LING)
        assert denied.status_code == absent.status_code == 404
        assert denied.json() == absent.json()
    spoofed = await runner.post("/api/documents", headers=LING, json=dict(MEDICAL, user_id="u01"))
    assert spoofed.status_code == 400
    assert (await runner.get(path, headers=ZHOU)).json() == doc
    assert (await runner.get("/api/profile", headers=ZHOU)).json()["profile"]["display_name"] == "小周"


async def test_contract_responses(client):
    errors = [
        (await client.put("/api/profile", headers=ZHOU, json={}), 400, "validation_error"),
        (await client.put("/api/profile", headers={**ZHOU, "Content-Type": "application/json"},
                    content=b"{"), 400, "validation_error"),
        (await client.delete("/api/documents/bad-id", headers=ZHOU), 400, "validation_error"),
        (await client.get("/api/profile"), 401, "unauthorized"),
        (await client.get("/api/profile", headers=ZHOU), 404, "not_found"),
    ]
    for response, status, code in errors:
        assert response.status_code == status
        error = response.json()["error"]
        assert error["code"] == code and error["message"]
        assert isinstance(error["fields"], dict) and error["missing"] == []
        if status == 400:
            assert error["fields"]
    responses = [resp for resp, _, _ in errors] + [await client.get("/healthz")]
    assert len({resp.headers["X-Request-ID"] for resp in responses}) == len(responses)
    for response in responses:
        assert response.headers["content-type"] == "application/json; charset=utf-8"


async def test_invalid_body_encoding(client):
    response = await client.put(
        "/api/profile", headers={**ZHOU, "Content-Type": "application/json"}, content=b"\xff"
    )
    assert response.status_code == 400
    assert response.json()["error"]["fields"]["body"]


@pytest.mark.parametrize(("days", "expected"), [
    (-1, "expired"), (0, "expiring_soon"), (1, "expiring_soon"), (7, "expiring_soon"),
    (20, "expiring_soon"), (30, "expiring_soon"), (31, "valid"),
])
def test_expiry_status(days, expected):
    assert dates.expiry_status(days) == expected


def test_shanghai_midnight(monkeypatch):
    class Clock:
        @staticmethod
        def now(tz):
            return datetime(2026, 12, 31, 16, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(dates, "datetime", Clock)
    assert dates.resolve_today() == date(2027, 1, 1)
    assert dates.resolve_today(date(2026, 1, 1)) == date(2026, 1, 1)


async def test_expiry_offline(runner, monkeypatch):
    def no_network(*args):
        pytest.fail("日期计算不应访问网络")

    monkeypatch.setitem(sys.modules, "sglang", None)
    monkeypatch.setattr(socket.socket, "connect", no_network)
    created = (await runner.post("/api/documents?today=2027-05-12", headers=ZHOU, json=MEDICAL)).json()
    assert created["days_left"] == 20
    for today, days, status in [
        ("2027-05-01", 31, "valid"), ("2027-05-02", 30, "expiring_soon"),
        ("2027-06-01", 0, "expiring_soon"), ("2027-06-02", -1, "expired"),
    ]:
        params = {"today": today}
        doc, = (await runner.get("/api/documents", headers=ZHOU, params=params)).json()
        assert (doc["days_left"], doc["expiry_status"]) == (days, status)
        assert (await runner.get("/api/profile", headers=ZHOU, params=params)).json()["documents"] == [doc]


@pytest.mark.parametrize("today", ["2027-02-29", "20270201", "2027-02-01T00:00:00Z", ""])
async def test_invalid_today(runner, today):
    response = await runner.post("/api/documents", params={"today": today}, headers=ZHOU, json=MEDICAL)
    assert response.status_code == 400
    assert "today" in response.json()["error"]["fields"]
    assert (await runner.get("/api/documents", headers=ZHOU)).json() == []


async def test_export_profile(runner):
    assert (await runner.get("/api/profile/export", headers=LING)).status_code == 404
    (await runner.put("/api/profile", headers=LING, json=PROFILE)).raise_for_status()
    (await runner.post("/api/documents", headers=LING, json=MEDICAL)).raise_for_status()
    (await runner.post("/api/documents", headers=ZHOU, json=MEDICAL)).raise_for_status()
    params = {"today": "2027-06-02"}
    live = (await runner.get("/api/profile", params=params, headers=ZHOU)).json()
    response = await runner.get("/api/profile/export", params=params, headers=ZHOU)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    snapshot = response.json()
    assert datetime.fromisoformat(snapshot.pop("exported_at")).tzinfo is not None
    assert snapshot == live
    doc, = snapshot["documents"]
    assert doc["user_id"] == "u01" and doc["days_left"] == -1


async def test_delete_profile(client):
    seed_demo()
    other = (await client.get("/api/profile", headers=LING)).json()
    old = (await client.get("/api/documents", headers=ZHOU)).json()
    assert old
    response = await client.delete("/api/profile", headers=ZHOU)
    assert response.status_code == 204 and not response.content
    seed_demo()
    assert (await client.get("/api/profile", headers=ZHOU)).status_code == 404
    assert (await client.get("/api/profile/export", headers=ZHOU)).status_code == 404
    assert (await client.get("/api/documents", headers=ZHOU)).json() == []
    assert (await client.post("/api/documents", headers=ZHOU, json=MEDICAL)).status_code == 404
    assert (await client.delete("/api/profile", headers=ZHOU)).status_code == 404
    assert (await client.get("/api/profile", headers=LING)).json() == other
    with db.database() as conn:
        assert not conn.execute("SELECT 1 FROM document WHERE user_id = 'u01'").fetchone()
    # 同名重建也不能找回已删除的条目。
    (await client.put("/api/profile", headers=ZHOU, json=PROFILE)).raise_for_status()
    assert (await client.get("/api/documents", headers=ZHOU)).json() == []
    for doc in old:
        assert (await client.get(f"/api/documents/{doc['id']}", headers=ZHOU)).status_code == 404


async def test_audit_log(runner):
    private = dict(PROFILE, emergency_contact="紧急联系人甲")
    (await runner.put("/api/profile", headers=ZHOU, json=private)).raise_for_status()
    first = (await runner.post("/api/documents", headers=ZHOU, json=MEDICAL)).json()
    second = (await runner.post("/api/documents", headers=ZHOU, json=MEDICAL)).json()
    path = f"/api/documents/{first['id']}"
    assert (await runner.delete(path, headers=LING)).status_code == 404
    assert (await runner.delete(path, headers=ZHOU)).status_code == 204
    assert (await runner.delete(path, headers=ZHOU)).status_code == 404
    (await runner.get("/api/profile/export", headers=ZHOU)).raise_for_status()
    (await runner.delete("/api/profile", headers=ZHOU)).raise_for_status()
    with db.database() as conn:
        rows = conn.execute("SELECT * FROM audit_log ORDER BY id").fetchall()
    assert [(row["action"], row["target"]) for row in rows] == [
        ("profile.create", "profile:u01"),
        ("profile.update", "profile:u01"),
        ("document.create", f"document:{first['id']}"),
        ("document.create", f"document:{second['id']}"),
        ("document.delete", f"document:{first['id']}"),
        ("document.delete", f"document:{second['id']}"),
        ("profile.delete", "profile:u01"),
    ]
    for row in rows:
        assert row["user_id"] == "u01" and row["at"]
        assert all(value not in str(dict(row)) for value in private.values())


async def test_audit_rollback(runner):
    with pytest.raises(RuntimeError):
        with db.database(write=True) as conn:
            conn.execute("DELETE FROM profile WHERE user_id = 'u01'")
            raise RuntimeError("模拟写入中断")
    with db.database() as conn:
        assert conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0] == 1
    assert (await runner.get("/api/profile", headers=ZHOU)).status_code == 200
