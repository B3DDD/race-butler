"""个人参赛档案与文档摘要。"""

import json
from datetime import date, datetime, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Header, HTTPException, Path, Response
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, JsonValue, field_validator

from app.db import database

router = APIRouter(prefix="/api")

UserId = Annotated[str, Header(alias="X-Demo-User")]
DocumentId = Annotated[int, Path(ge=1, le=2**63 - 1)]


class ProfileInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    display_name: str = Field(min_length=1)
    home_city: str = Field(min_length=1)
    emergency_contact: str | None = None


def parse_date(value: str) -> date:
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError("日期格式应为 YYYY-MM-DD")
    return date.fromisoformat(value)


CalendarDate = Annotated[date, BeforeValidator(parse_date)]


class DocumentInput(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    type: Literal["certificate", "medical", "insurance"]
    title: str | None = None
    issued_at: CalendarDate | None = None
    valid_until: CalendarDate
    detail: dict[str, JsonValue] | None = None

    @field_validator("valid_until")
    @classmethod
    def check_interval(cls, value, info):
        issued_at = info.data.get("issued_at")
        if issued_at and value < issued_at:
            raise ValueError("有效期不能早于签发日")
        return value


def document_summary(row) -> dict:
    result = dict(row)
    raw = result.pop("detail_json")
    result["detail"] = json.loads(raw) if raw is not None else None
    result["simulated"] = True
    return result


def documents_for(conn, user_id: str) -> list[dict]:
    rows = conn.execute("SELECT * FROM document WHERE user_id = ? ORDER BY id", (user_id,))
    return [document_summary(row) for row in rows]


def find_document(conn, user_id: str, document_id: int) -> dict:
    row = conn.execute(
        "SELECT * FROM document WHERE id = ? AND user_id = ?", (document_id, user_id)
    ).fetchone()
    if row is None:
        raise HTTPException(404, "文档不存在")
    return document_summary(row)


def profile_snapshot(conn, user_id: str) -> dict:
    row = conn.execute("SELECT * FROM profile WHERE user_id = ?", (user_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "档案不存在")
    return {"profile": {**row, "simulated": True}, "documents": documents_for(conn, user_id)}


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


@router.get("/documents")
def list_documents(user_id: UserId):
    with database() as conn:
        return documents_for(conn, user_id)


@router.post("/documents", status_code=201)
def create_document(user_id: UserId, body: DocumentInput):
    detail = json.dumps(body.detail, ensure_ascii=False) if body.detail is not None else None
    with database(write=True) as conn:
        if not conn.execute("SELECT 1 FROM profile WHERE user_id = ?", (user_id,)).fetchone():
            raise HTTPException(404, "档案不存在")
        cursor = conn.execute(
            """INSERT INTO document(user_id, type, title, issued_at, valid_until, detail_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, body.type, body.title, body.issued_at.isoformat() if body.issued_at else None,
             body.valid_until.isoformat(), detail),
        )
        return find_document(conn, user_id, cursor.lastrowid)


@router.get("/documents/{id}")
def get_document(id: DocumentId, user_id: UserId):
    with database() as conn:
        return find_document(conn, user_id, id)


@router.delete("/documents/{id}", status_code=204)
def delete_document(id: DocumentId, user_id: UserId):
    with database(write=True) as conn:
        deleted = conn.execute("DELETE FROM document WHERE id = ? AND user_id = ?", (id, user_id))
        if not deleted.rowcount:
            raise HTTPException(404, "文档不存在")
    return Response(status_code=204)
