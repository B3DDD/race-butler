import httpx
import pytest

from app import db
from app.butler_api import app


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
