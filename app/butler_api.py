"""跑赛管家 BFF，仅供本机演示。"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.db import init_db
from app.profile import router
from app.seed import DEMO_USERS


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


# 默认交互文档需要 CDN，离线版不加载。
app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)
app.include_router(router)


@app.middleware("http")
async def demo_identity(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        users = request.headers.getlist("X-Demo-User")
        if len(users) != 1 or users[0] not in DEMO_USERS:
            return JSONResponse({"detail": "请提供有效的演示身份"}, status_code=401)
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    fields = {}
    for item in exc.errors():
        loc = item["loc"]
        key = loc[1] if len(loc) > 1 and isinstance(loc[1], str) else loc[0]
        fields[key] = "必填" if item["type"] == "missing" else "格式不正确"
    return JSONResponse(
        {"error": {"code": "validation_error", "message": "请核对输入", "fields": fields,
                   "missing": []}},
        status_code=400,
    )


@app.get("/healthz")
def health():
    return {"status": "ok"}
