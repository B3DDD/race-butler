"""本地合成样本。只在显式初始化时写入，不在服务重启时重建档案。"""

import json

from app.db import database, init_db

# 用户 ID 与姓名见 docs/API-contract.md §9。城市与文档均为演示数据。
DEMO_USERS = {
    "u01": ("小周", "上海"),
    "u02": ("阿玲", "杭州"),
    "u03": ("老吴", "南京"),
    "u04": ("小雅", "苏州"),
    "u05": ("大鹏", "成都"),
}


def seed_demo() -> None:
    init_db()
    with database(write=True) as conn:
        for user_id, (name, city) in DEMO_USERS.items():
            # 一键启动可能再次执行 seed，尊重用户主动删除的档案。
            if conn.execute(
                "SELECT 1 FROM audit_log WHERE user_id = ? AND action = 'profile.delete'",
                (user_id,),
            ).fetchone():
                continue
            created = conn.execute(
                """INSERT INTO profile(user_id, display_name, home_city, updated_at)
                   VALUES (?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                   ON CONFLICT(user_id) DO NOTHING""",
                (user_id, name, city),
            )
            if not created.rowcount:
                continue
            certificate = {"distance": "full", "finish_date": "2026-08-01"}
            conn.executemany(
                """INSERT INTO document(user_id, type, issued_at, valid_until, detail_json)
                   VALUES (?, ?, ?, ?, ?)""",
                [
                    (user_id, "certificate", "2026-08-01", "2028-08-01", json.dumps(certificate)),
                    (user_id, "medical", "2026-12-01", "2027-01-31", None),
                ],
            )


if __name__ == "__main__":
    seed_demo()
