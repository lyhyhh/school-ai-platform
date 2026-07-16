"""培英中学 AI 教务平台 — 后端入口"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from db.session import engine, async_session
from db.base import Base
from common.errors import AppException
from starlette.responses import JSONResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动/关闭生命周期"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as db:
        from modules.accounts.service import seed_users
        from modules.wendy.service import seed_templates
        from modules.wendy.substitute_service import seed_substitute_data
        await seed_users(db)
        await seed_templates(db)
        await seed_substitute_data(db)

    yield
    await engine.dispose()


app = FastAPI(
    title="培英中学 AI 教务平台 API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── 统一错误处理 ────────────────────────────────

@app.exception_handler(AppException)
async def app_exception_handler(request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "message": exc.detail["message"] if isinstance(exc.detail, dict) else str(exc.detail)},
    )


# ─── 注册路由 ──────────────────────────────────────

from modules.accounts.router import router as accounts_router
from modules.wendy.router import router as wendy_router

app.include_router(accounts_router, prefix="/api/v1")
app.include_router(wendy_router, prefix="/api/v1")


# ─── 健康检查 ─────────────────────────────────────

@app.get("/api/v1/health")
async def health():
    return {"status": "ok", "modules": ["accounts", "wendy"]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
