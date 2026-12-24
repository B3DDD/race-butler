"""SQLite 连接只在当前操作中使用，退出时提交或回滚并关闭。"""

import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "butler.db"


@contextmanager
def database(*, write: bool = False):
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield conn


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    ensure_schema()


def ensure_schema() -> None:
    """在已有 F01 数据库上也可重复执行，保留用户档案和导入记录。"""
    with database(write=True) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS season_race (
                user_id TEXT NOT NULL,
                race_id TEXT NOT NULL,
                added_at TEXT NOT NULL,
                PRIMARY KEY (user_id, race_id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS plan_task (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                race_id TEXT NOT NULL,
                race_name TEXT,
                kind TEXT NOT NULL CHECK(kind IN (
                    'entry_open', 'entry_close', 'draw', 'pickup', 'race_day', 'week_before'
                )),
                title TEXT NOT NULL,
                due_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'done')),
                completed_at TEXT,
                created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
                UNIQUE(user_id, race_id, kind),
                FOREIGN KEY (user_id, race_id) REFERENCES season_race(user_id, race_id)
                    ON DELETE CASCADE
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS task_due ON plan_task(user_id, due_date, id)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS profile (
                user_id TEXT PRIMARY KEY NOT NULL,
                display_name TEXT NOT NULL,
                home_city TEXT NOT NULL,
                emergency_contact TEXT,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS document (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL REFERENCES profile(user_id) ON DELETE CASCADE,
                type TEXT NOT NULL CHECK(type IN ('certificate', 'medical', 'insurance')),
                title TEXT,
                issued_at TEXT,
                valid_until TEXT NOT NULL,
                detail_json TEXT
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS document_owner ON document(user_id)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                action TEXT NOT NULL,
                target TEXT NOT NULL,
                at TEXT NOT NULL
            )
        """)
        # 固定表名和操作，触发器随业务事务提交，级联删除和种子写入也不会漏记。
        for table, key in (("profile", "user_id"), ("document", "id")):
            for event, action, row in (
                ("INSERT", "create", "NEW"),
                ("UPDATE", "update", "NEW"),
                ("DELETE", "delete", "OLD"),
            ):
                conn.execute(f"""
                    CREATE TRIGGER IF NOT EXISTS audit_{table}_{action}
                    AFTER {event} ON {table}
                    BEGIN
                        INSERT INTO audit_log(user_id, action, target, at)
                        VALUES ({row}.user_id, '{table}.{action}', '{table}:' || {row}.{key},
                                strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
                    END
                """)
