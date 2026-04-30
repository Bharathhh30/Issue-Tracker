from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.redis.client import close_redis_pool, init_redis_pool
from app.routers.projects import router as projects_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    await init_redis_pool()
    yield
    await close_redis_pool()


app = FastAPI(
    title="Project Service",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(projects_router, prefix="/api/v1")


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "healthy"}
