import pytest

from app import db
from app.race_client import RaceCard
from app.timeline import generate_tasks, upsert_tasks
from mocks import race_api

pytestmark = pytest.mark.anyio
SUZHOU = "run-2027-suzhou"
NINGBO = "run-2027-ningbo"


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
