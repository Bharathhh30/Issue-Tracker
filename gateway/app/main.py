"""FastAPI application factory — CORS, lifespan, router mounting, health check."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from app.clients import close_clients, get_auth_client, init_clients
from app.config import settings
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.request_id import RequestIDMiddleware
from app.redis.client import close_redis_pools, get_blacklist_pool, get_redis_pool
from app.routers.auth_proxy import router as auth_router
from app.routers.project_proxy import router as project_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage startup and shutdown.

    Startup: warm Redis pools, create httpx clients for upstream services.
    Shutdown: close all connections cleanly.
    """
    # Warm Redis pools
    await get_redis_pool()
    await get_blacklist_pool()

    # Create one persistent httpx client per upstream — not per-request
    await init_clients(
        auth_url=settings.AUTH_SERVICE_URL,
        project_url=settings.PROJECT_SERVICE_URL,
    )

    yield

    # Shutdown
    await close_redis_pools()
    await close_clients()


app = FastAPI(
    title="API Gateway",
    version="1.0.0",
    lifespan=lifespan,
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
app.add_middleware(RequestIDMiddleware)
app.add_middleware(RateLimitMiddleware)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(project_router, prefix="/api/v1")


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    """Liveness probe — returns 200 immediately, no upstream calls."""
    return {"status": "ok", "service": settings.SERVICE_NAME}


@app.get("/.well-known/jwks.json", tags=["auth-proxy"])
async def jwks_proxy() -> Response:
    """Proxy the JWKS endpoint from auth-service — public, no JWT required."""
    client = get_auth_client()
    try:
        resp = await client.get("/.well-known/jwks.json")
    except httpx.ConnectError:
        return JSONResponse(
            content={"detail": "Upstream service unavailable.", "code": "BAD_GATEWAY"},
            status_code=502,
        )
    return Response(
        content=resp.content,
        status_code=resp.status_code,
        media_type="application/json",
    )
