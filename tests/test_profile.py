import pytest
from fastapi.testclient import TestClient

from app import db
from app.butler_api import app
from app.seed import seed_demo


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
