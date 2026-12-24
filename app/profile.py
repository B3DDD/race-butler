"""个人参赛档案与文档摘要。"""

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.db import database
from app.seed import DEMO_USERS

router = APIRouter(prefix="/api")


def demo_user(x_demo_user: Annotated[str | None, Header()] = None) -> str:
    if x_demo_user not in DEMO_USERS:
        raise HTTPException(401, "请提供有效的演示身份")
    return x_demo_user


UserId = Annotated[str, Depends(demo_user)]


class ProfileInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    display_name: str = Field(min_length=1)
    home_city: str = Field(min_length=1)
    emergency_contact: str | None = None


def profile_snapshot(conn, user_id: str) -> dict:
    row = conn.execute("SELECT * FROM profile WHERE user_id = ?", (user_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "档案不存在")
    return {"profile": {**row, "simulated": True}, "documents": []}


@router.get("/profile")
def get_profile(user_id: UserId):
    with database() as conn:
        return profile_snapshot(conn, user_id)


@router.put("/profile")
def put_profile(user_id: UserId, body: ProfileInput):
    with database(write=True) as conn:
        conn.execute(
            """INSERT INTO profile(user_id, display_name, home_city, emergency_contact, updated_at)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(user_id) DO UPDATE SET
                 display_name = excluded.display_name,
                 home_city = excluded.home_city,
                 emergency_contact = excluded.emergency_contact,
                 updated_at = excluded.updated_at""",
            (user_id, body.display_name, body.home_city, body.emergency_contact,
             datetime.now(timezone.utc).isoformat()),
        )
        return profile_snapshot(conn, user_id)
