import pytest
from fastapi.testclient import TestClient

from app import db
from app.butler_api import app
from app.seed import seed_demo

ZHOU = {"X-Demo-User": "u01"}
LING = {"X-Demo-User": "u02"}
PROFILE = {"display_name": "小周", "home_city": "上海"}


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "butler.db"
    monkeypatch.setattr(db, "DB_PATH", path)
    return path


@pytest.fixture
def client(db_path):
    with TestClient(app) as http:
        yield http


def test_health(client, db_path):
    assert client.get("/healthz").status_code == 200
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


def test_profile_round_trip(client):
    response = client.put("/api/profile", headers=ZHOU, json=PROFILE)
    assert response.status_code == 200
    saved = client.get("/api/profile", headers=ZHOU).json()
    assert PROFILE.items() <= saved["profile"].items()
    assert saved["profile"]["simulated"] is True
    assert saved["documents"] == []
    updated = dict(PROFILE, home_city="杭州", emergency_contact="演示联系人")
    assert client.put("/api/profile", headers=ZHOU, json=updated).status_code == 200
    assert updated.items() <= client.get("/api/profile", headers=ZHOU).json()["profile"].items()


@pytest.mark.parametrize("field", ["display_name", "home_city"])
@pytest.mark.parametrize("value", [None, "  ", 42])
def test_profile_required_fields(client, field, value):
    body = PROFILE.copy()
    if value is None:
        del body[field]
    else:
        body[field] = value
    response = client.put("/api/profile", headers=ZHOU, json=body)
    assert response.status_code == 400
    assert field in response.json()["error"]["fields"]
    assert client.get("/api/profile", headers=ZHOU).status_code == 404
