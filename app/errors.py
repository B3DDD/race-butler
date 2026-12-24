"""各接口共用的错误体。"""

from fastapi.responses import JSONResponse


def error_response(
    status: int, code: str, message: str,
    fields: dict | None = None, *, missing: list[str] | None = None,
):
    return JSONResponse(
        {"error": {"code": code, "message": message, "fields": fields or {}, "missing": missing or []}},
        status_code=status,
    )
