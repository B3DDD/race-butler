"""参赛时间线。任务随赛季导入写入，进度只由跑者修改。"""

import sqlite3
from datetime import date, timedelta

from fastapi import APIRouter

from app.dates import Today
from app.db import database
from app.profile import UserId
from app.race_client import RaceCard

router = APIRouter(prefix="/api")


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


@router.get("/timeline")
def timeline(user_id: UserId, today: Today):
    with database() as conn:
        rows = conn.execute(
            """SELECT id, race_id, race_name, kind, title, due_date, status, completed_at
               FROM plan_task WHERE user_id = ? ORDER BY due_date, id""",
            (user_id,),
        )
        tasks = [
            {**row, "days_left": (date.fromisoformat(row["due_date"]) - today).days}
            for row in rows
        ]
    return {"tasks": tasks}
