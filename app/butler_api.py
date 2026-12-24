"""跑赛管家 BFF，仅供本机演示。"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


# 默认交互文档需要 CDN，离线版不加载。
app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)


@app.get("/healthz")
def health():
    return {"status": "ok"}
