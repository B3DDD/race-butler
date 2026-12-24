"""参赛时间线。任务随赛季导入写入，进度只由跑者修改。"""

import sqlite3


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
