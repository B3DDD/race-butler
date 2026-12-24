import socket
import sqlite3
import sys
from datetime import datetime, timezone

import pytest

from app import dates, db
from app.race_client import RaceCard
from app.timeline import generate_tasks, upsert_tasks
from mocks import race_api

pytestmark = pytest.mark.anyio
SUZHOU = "run-2027-suzhou"
NINGBO = "run-2027-ningbo"
ZHOU = {"X-Demo-User": "u01"}
LING = {"X-Demo-User": "u02"}
TODAY = "/api/timeline/today"


@pytest.fixture
def full_race():
    return RaceCard.model_validate(race_api.RACES[SUZHOU])


@pytest.fixture
def sparse_race():
    return RaceCard.model_validate(race_api.RACES[NINGBO])


def test_task_schema_and_upsert(db_path):
    db.init_db()
    task = {
        "user_id": "u01", "race_id": "race-a", "race_name": "示例赛",
        "kind": "draw", "title": "抽签", "due_date": "2027-01-06",
    }
    with db.database(write=True) as conn:
        conn.execute("INSERT INTO season_race VALUES ('u01', 'race-a', '2026-12-24')")
        upsert_tasks(conn, [task])
        original = conn.execute("SELECT * FROM plan_task").fetchone()
        assert original["status"] == "pending" and original["completed_at"] is None
    db.ensure_schema()
    with db.database(write=True) as conn:
        upsert_tasks(conn, [task, dict(task, due_date="2027-01-07")])
        updated, = conn.execute("SELECT * FROM plan_task")
        assert updated["id"] == original["id"]
        assert updated["created_at"] == original["created_at"]
        assert updated["due_date"] == "2027-01-07"
        assert "days_left" not in updated.keys()


def test_generate_all_kinds(full_race):
    tasks = generate_tasks("u01", full_race)
    assert len(tasks) == 6
    assert all(t["user_id"] == "u01" and t["race_id"] == SUZHOU for t in tasks)
    assert {t["kind"]: (t["title"], t["due_date"]) for t in tasks} == {
        "entry_open": ("报名开始", "2027-01-12"),
        "entry_close": ("报名截止", "2027-02-11"),
        "draw": ("抽签", "2027-02-18"),
        "pickup": ("领物", "2027-03-12"),
        "race_day": ("比赛日", "2027-03-13"),
        "week_before": ("赛前 1 周检查", "2027-03-06"),
    }


def test_missing_optional_dates(sparse_race):
    tasks = generate_tasks("u01", sparse_race)
    assert {t["kind"] for t in tasks} == {"entry_open", "race_day", "week_before"}
    assert all("抽签" not in t["title"] for t in tasks)


@pytest.mark.parametrize("missing", [None, "", "TBD", " tbd "])
def test_no_task_without_source_date(missing):
    card = RaceCard.model_validate({
        "race_id": "race-x", "evidence": race_api.RACES[SUZHOU]["evidence"],
        "entry_open": missing, "entry_close": missing, "draw_date": missing,
        "pickup_start": missing, "race_date": missing,
    })
    assert generate_tasks("u01", card) == []


def test_week_before_across_year():
    card = RaceCard.model_validate(dict(race_api.RACES[NINGBO], race_date="2027-01-03"))
    tasks = {t["kind"]: t["due_date"] for t in generate_tasks("u01", card)}
    assert tasks["week_before"] == "2026-12-27"


async def add(client, *ids, headers=ZHOU):
    return await client.post("/api/season/races", headers=headers, json={"race_ids": ids})


async def tasks(client, path="/api/timeline", headers=ZHOU, **params):
    response = await client.get(path, headers=headers, params=params)
    response.raise_for_status()
    return response.json()["tasks"]


async def test_import_populates_timeline(bff):
    assert await tasks(bff) == []
    (await add(bff, SUZHOU)).raise_for_status()
    result = await tasks(bff)
    assert len(result) == 6
    assert [t["kind"] for t in result] == [
        "entry_open", "entry_close", "draw", "week_before", "pickup", "race_day"
    ]
    for task in result:
        assert set(task) == {
            "id", "race_id", "race_name", "kind", "title", "due_date", "status",
            "completed_at", "days_left",
        }
        assert task["race_name"] == race_api.RACES[SUZHOU]["name"]
        assert task["status"] == "pending" and task["completed_at"] is None


async def test_failed_import_leaves_no_tasks(bff):
    assert (await add(bff, SUZHOU, "not-a-race")).status_code == 400
    assert not await tasks(bff)
    with db.database(write=True) as conn:
        conn.execute("""
            CREATE TRIGGER fail_draw BEFORE INSERT ON plan_task WHEN NEW.kind = 'draw'
            BEGIN SELECT RAISE(ABORT, '模拟任务写入失败'); END
        """)
    with pytest.raises(sqlite3.IntegrityError):
        await add(bff, NINGBO, SUZHOU)
    assert await tasks(bff) == []
    assert (await bff.get("/api/season", headers=ZHOU)).json()["races"] == []


async def test_default_window_and_one_day(bff, monkeypatch):
    monkeypatch.setitem(race_api.RACES[SUZHOU], "draw_date", "2027-01-06")
    (await add(bff, SUZHOU)).raise_for_status()
    task, = await tasks(bff, TODAY, today="2027-01-03")
    assert task["kind"] == "draw" and task["days_left"] == 3
    assert await tasks(bff, TODAY, today="2027-01-03", window=1) == []


async def test_window_includes_both_boundaries(bff):
    (await add(bff, SUZHOU, NINGBO)).raise_for_status()
    result = await tasks(bff, TODAY, today="2027-03-06")
    assert [(task["kind"], task["days_left"]) for task in result] == [
        ("week_before", 0), ("pickup", 6), ("race_day", 7)
    ]
    tomorrow = await tasks(bff, TODAY, today="2027-03-07", window=6)
    assert [task["days_left"] for task in tomorrow] == [5, 6]
    assert await tasks(bff, TODAY, today="2027-03-14", window=30) == []


async def test_full_timeline_sort_and_filter(bff):
    (await add(bff, SUZHOU, NINGBO)).raise_for_status()
    result = await tasks(bff, today="2027-01-17")
    assert len(result) == 9
    assert result == sorted(result, key=lambda t: t["due_date"])
    filtered = await tasks(bff, today="2027-01-17", race_id=NINGBO)
    assert filtered == [task for task in result if task["race_id"] == NINGBO]
    assert [task["days_left"] for task in filtered] == [-60, -7, 0]
    assert await tasks(bff, race_id="not-in-season") == []


async def test_complete_and_uncomplete_persist(bff):
    (await add(bff, NINGBO)).raise_for_status()
    today = "2027-01-17"
    task, = await tasks(bff, TODAY, today=today)
    url = f"/api/tasks/{task['id']}"
    response = await bff.post(url + "/complete", headers=ZHOU)
    assert response.status_code == 200
    done = response.json()
    assert done["id"] == task["id"] and done["status"] == "done"
    assert datetime.fromisoformat(done["completed_at"].replace("Z", "+00:00")).tzinfo
    db.init_db()
    assert await tasks(bff, TODAY, today=today) == []
    assert (await tasks(bff, today=today))[-1] == {**task, **done}
    assert (await bff.post(url + "/complete", headers=ZHOU)).json() == done
    pending = {"id": task["id"], "status": "pending", "completed_at": None}
    assert (await bff.post(url + "/uncomplete", headers=ZHOU)).json() == pending
    db.init_db()
    assert await tasks(bff, TODAY, today=today) == [task]


@pytest.mark.parametrize("action", ["complete", "uncomplete"])
async def test_owner_only(bff, action):
    (await add(bff, SUZHOU)).raise_for_status()
    assert await tasks(bff, headers=LING) == []
    (await add(bff, SUZHOU, headers=LING)).raise_for_status()
    mine = (await tasks(bff))[0]
    other = (await tasks(bff, headers=LING))[0]
    assert mine["id"] != other["id"]
    if action == "uncomplete":
        (await bff.post(f"/api/tasks/{mine['id']}/complete", headers=ZHOU)).raise_for_status()
    before = await tasks(bff)
    denied = await bff.post(f"/api/tasks/{mine['id']}/{action}?user_id=u01", headers=LING)
    absent = await bff.post(f"/api/tasks/99999/{action}", headers=LING)
    assert denied.status_code == absent.status_code == 404
    assert denied.json() == absent.json()
    assert await tasks(bff) == before
    assert (await tasks(bff, headers=LING))[0] == other


@pytest.mark.parametrize(("method", "path"), [
    ("GET", "/api/timeline"), ("GET", TODAY),
    ("POST", "/api/tasks/1/complete"), ("POST", "/api/tasks/1/uncomplete"),
])
async def test_identity_required(client, method, path):
    response = await client.request(method, path)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


async def test_shanghai_today_and_override(bff, monkeypatch):
    class Clock:
        @staticmethod
        def now(tz):
            return datetime(2027, 1, 16, 16, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(dates, "datetime", Clock)
    (await add(bff, NINGBO)).raise_for_status()
    current, = await tasks(bff, TODAY)
    assert current["days_left"] == 0
    previous, = await tasks(bff, TODAY, today="2027-01-16")
    assert previous == {**current, "days_left": 1}
    assert (await tasks(bff, today="2027-01-18"))[-1]["days_left"] == -1
    assert (await tasks(bff))[-1] == current


@pytest.mark.parametrize("invalid", ["2027-02-29", "20270106", "2027-01-06T00:00:00Z"])
async def test_today_rejects_invalid_input(client, invalid):
    result = await client.get(TODAY, headers=ZHOU, params={"today": invalid})
    assert result.status_code == 400
    assert "today" in result.json()["error"]["fields"]


async def test_no_model_or_network_for_timeline(bff, monkeypatch):
    def no_network(*args):
        pytest.fail("任务生成和进度管理不应请求外部服务")

    monkeypatch.setitem(sys.modules, "sglang", None)
    monkeypatch.setattr(socket.socket, "connect", no_network)
    (await add(bff, NINGBO)).raise_for_status()  # race-api 由进程内 ASGI 提供
    task, = await tasks(bff, TODAY, today="2027-01-17")
    response = await bff.post(f"/api/tasks/{task['id']}/complete", headers=ZHOU)
    assert response.status_code == 200
    assert (await tasks(bff))[-1]["status"] == "done"


@pytest.mark.parametrize("invalid", ["0", "31", "abc", "-1", "1.5", ""])
async def test_window_validation(client, invalid):
    result = await client.get(TODAY, headers=ZHOU, params={"window": invalid})
    assert result.status_code == 400
    error = result.json()["error"]
    assert error["code"] == "validation_error" and "window" in error["fields"]


async def test_retry_and_reschedule_preserve_progress(bff, monkeypatch):
    (await add(bff, SUZHOU, SUZHOU)).raise_for_status()
    before = await tasks(bff, today="2027-02-15")
    assert len(before) == 6
    draw = next(t for t in before if t["kind"] == "draw")
    done = (await bff.post(f"/api/tasks/{draw['id']}/complete", headers=ZHOU)).json()
    (await add(bff, SUZHOU)).raise_for_status()
    assert await tasks(bff, today="2027-02-15") == [
        {**t, **done} if t["kind"] == "draw" else t for t in before
    ]
    monkeypatch.setitem(race_api.RACES[SUZHOU], "draw_date", "2027-02-20")
    (await add(bff, SUZHOU)).raise_for_status()
    after = await tasks(bff, today="2027-02-15")
    assert len(after) == 6
    assert next(t for t in after if t["kind"] == "draw") == {
        **draw, **done, "due_date": "2027-02-20", "days_left": 5
    }


async def test_reimport_pre_timeline_season(bff):
    with db.database(write=True) as conn:
        conn.execute("INSERT INTO season_race VALUES ('u01', ?, '2026-12-24')", (NINGBO,))
    result = (await add(bff, NINGBO)).json()
    assert result["existing"] == [NINGBO] and result["added"] == []
    assert len(await tasks(bff)) == 3


async def test_nine_races_include_later_race_entry_and_same_day_tasks(bff):
    ids = [key for key in race_api.RACES if key.startswith("run-2027-")]
    (await add(bff, *ids)).raise_for_status()
    assert len(await tasks(bff)) == 37
    visible = await tasks(bff, TODAY, today="2027-03-06")
    assert [(t["race_id"], t["kind"], t["days_left"]) for t in visible] == [
        (SUZHOU, "week_before", 0),
        ("run-2027-wuxi", "week_before", 1),
        ("run-2027-shanghai", "entry_open", 4),
        (SUZHOU, "pickup", 6),
        (SUZHOU, "race_day", 7),
        ("run-2027-nanjing", "week_before", 7),
    ]
