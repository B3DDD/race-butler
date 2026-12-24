import pytest

from app import db
from app.timeline import upsert_tasks

pytestmark = pytest.mark.anyio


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
