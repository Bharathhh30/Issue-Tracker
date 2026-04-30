"""FastAPI application factory — middleware, lifespan, and router mounting."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db.init_db import run_migrations
from app.redis.client import close_redis_pool, get_redis_pool
from app.routers.v1.auth import auth_router, jwks_router
from app.routers.v1.internal import router as internal_router
from app.routers.v1.mfa import mfa_router
from app.routers.v1.users import router as users_router
from app.services.jwt_handler import validate_rsa_keys


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application startup and shutdown.

    On startup: validates RSA keys, optionally runs Alembic migrations
    (development only), then warms up the Redis connection pool.
    On shutdown: closes the Redis pool cleanly.
    """
    validate_rsa_keys()

    if settings.ENVIRONMENT == "development":
        await run_migrations()

    await get_redis_pool()
    yield
    await close_redis_pool()


app = FastAPI(
    title="Auth Service",
    version="1.0.0",
    lifespan=lifespan,
    # Disable docs in production — internal service, not public-facing
    docs_url="/docs" if settings.ENVIRONMENT == "development" else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# /api/v1/* — versioned public endpoints
app.include_router(auth_router, prefix="/api/v1")
app.include_router(mfa_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")

# /internal/* — private service-to-service, never exposed via Gateway or Nginx
app.include_router(internal_router)

# /.well-known/jwks.json — consumed by Gateway and project-service for RS256 verification
app.include_router(jwks_router)
