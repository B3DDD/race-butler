import pytest
from fastapi.testclient import TestClient

from app import db
from app.butler_api import app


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
