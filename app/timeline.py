"""参赛时间线。任务随赛季导入写入，进度只由跑者修改。"""

import sqlite3
from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query

from app.dates import Today
from app.db import database
from app.profile import UserId
from app.race_client import RaceCard

router = APIRouter(prefix="/api")
TaskId = Annotated[int, Path(ge=1, le=2**63 - 1)]


def generate_tasks(user_id: str, race: RaceCard) -> list[dict]:
    """只从已知日期生成节点，赛前检查按日历日减七天。"""
    day = race.race_date
    check = day - timedelta(days=7) if day and day.toordinal() > 7 else None
    milestones = (
        ("entry_open", "报名开始", race.entry_open),
        ("entry_close", "报名截止", race.entry_close),
        ("draw", "抽签", race.draw_date),
        ("pickup", "领物", race.pickup_start),
        ("race_day", "比赛日", day),
        ("week_before", "赛前 1 周检查", check),
    )
    return [
        {
            "user_id": user_id, "race_id": race.race_id, "race_name": race.name,
            "kind": kind, "title": title, "due_date": due.isoformat(),
        }
        for kind, title, due in milestones if due is not None
    ]


def upsert_tasks(conn: sqlite3.Connection, tasks: list[dict]) -> None:
    # 更新来源字段，不替换已有任务的主键、完成状态和时间戳。
    conn.executemany(
        """INSERT INTO plan_task(user_id, race_id, race_name, kind, title, due_date)
           VALUES (:user_id, :race_id, :race_name, :kind, :title, :due_date)
           ON CONFLICT(user_id, race_id, kind) DO UPDATE SET
               race_name = excluded.race_name,
               title = excluded.title,
               due_date = excluded.due_date""",
        tasks,
    )


def _read_tasks(
    user_id: str, today: date, *, race_id: str | None = None, window: int | None = None
) -> dict:
    query = """SELECT id, race_id, race_name, kind, title, due_date, status, completed_at
               FROM plan_task WHERE user_id = ?"""
    params = [user_id]
    if race_id is not None:
        query += " AND race_id = ?"
        params.append(race_id)
    if window is not None:
        end = today + timedelta(days=min(window, (date.max - today).days))
        query += " AND status = 'pending' AND due_date BETWEEN ? AND ?"
        params.extend([today.isoformat(), end.isoformat()])
    with database() as conn:
        rows = conn.execute(query + " ORDER BY due_date, id", params)
        tasks = [
            {**row, "days_left": (date.fromisoformat(row["due_date"]) - today).days}
            for row in rows
        ]
    return {"tasks": tasks}


@router.get("/timeline")
def timeline(user_id: UserId, today: Today, race_id: str | None = None):
    return _read_tasks(user_id, today, race_id=race_id)


@router.get("/timeline/today")
def today_tasks(user_id: UserId, today: Today, window: int = Query(7, ge=1, le=30)):
    return _read_tasks(user_id, today, window=window)


def _set_done(user_id: str, task_id: int, done: bool) -> dict:
    with database(write=True) as conn:
        # 重试完成请求时保留第一次的时间。演示日期不影响真实操作时间。
        conn.execute(
            """UPDATE plan_task SET status = ?,
                   completed_at = CASE WHEN ? THEN
                       COALESCE(completed_at, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                       ELSE NULL END
               WHERE id = ? AND user_id = ?""",
            ("done" if done else "pending", done, task_id, user_id),
        )
        row = conn.execute(
            "SELECT id, status, completed_at FROM plan_task WHERE id = ? AND user_id = ?",
            (task_id, user_id),
        ).fetchone()
        if row is None:
            raise HTTPException(404, "任务不存在")
        return dict(row)


@router.post("/tasks/{id}/complete")
def complete(id: TaskId, user_id: UserId):
    return _set_done(user_id, id, True)


@router.post("/tasks/{id}/uncomplete")
def uncomplete(id: TaskId, user_id: UserId):
    return _set_done(user_id, id, False)
