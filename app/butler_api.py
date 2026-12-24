"""跑赛管家 BFF，仅供本机演示。"""

from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.db import init_db
from app.profile import router as profile_router
from app.race_client import RaceAPIUnavailable
from app.season import router as season_router
from app.seed import DEMO_USERS


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


# 默认交互文档需要 CDN，离线版不加载。
app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)
app.include_router(profile_router)
app.include_router(season_router)


def error_response(status: int, code: str, message: str, fields: dict | None = None):
    return JSONResponse(
        {"error": {"code": code, "message": message, "fields": fields or {}, "missing": []}},
        status_code=status,
    )


@app.middleware("http")
async def request_context(request: Request, call_next):
    protected = request.scope["path"].startswith("/api/")
    users = request.headers.getlist("X-Demo-User")
    if protected and (len(users) != 1 or users[0] not in DEMO_USERS):
        response = error_response(401, "unauthorized", "请提供有效的演示身份")
    else:
        response = await call_next(request)
    response.headers["X-Request-ID"] = uuid4().hex
    if response.headers.get("content-type") == "application/json":
        response.headers["Content-Type"] = "application/json; charset=utf-8"
    if protected:
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RaceAPIUnavailable)
async def race_api_error(request: Request, exc: RaceAPIUnavailable):
    return error_response(503, "race_api_unavailable", "本地 race-api 不可用，请检查赛事服务")


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    if exc.status_code == 400:
        # 请求体无法解码时，FastAPI 会在字段校验之前终止。
        return error_response(400, "validation_error", "请核对输入", {"body": "格式不正确"})
    code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
    response = error_response(exc.status_code, code, str(exc.detail))
    if exc.headers:
        response.headers.update(exc.headers)
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    fields = {}
    for item in exc.errors():
        loc = item["loc"]
        key = loc[1] if len(loc) > 1 and isinstance(loc[1], str) else "body"
        fields[key] = "必填" if item["type"] == "missing" else "格式不正确"
    return error_response(400, "validation_error", "请核对输入", fields)


@app.get("/healthz")
def health():
    return {"status": "ok"}
