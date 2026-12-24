"""按上海本地日历日计算，不依赖主机时区或模型。"""

from datetime import date, datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends
from pydantic import BeforeValidator

SHANGHAI = timezone(timedelta(hours=8), "Asia/Shanghai")


def parse_date(value: str) -> date:
    if isinstance(value, str):
        parsed = date.fromisoformat(value)
        if parsed.isoformat() == value:
            return parsed
    raise ValueError("日期格式应为 YYYY-MM-DD")


CalendarDate = Annotated[date, BeforeValidator(parse_date)]


def resolve_today(today: CalendarDate | None = None) -> date:
    return today or datetime.now(SHANGHAI).date()


Today = Annotated[date, Depends(resolve_today)]


def expiry_status(days_left: int) -> str:
    if days_left < 0:
        return "expired"
    if days_left <= 30:
        return "expiring_soon"
    return "valid"
