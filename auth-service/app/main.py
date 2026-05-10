"""FastAPI application factory — middleware, lifespan, and router mounting."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import app.models  # noqa: F401 — needed for Alembic to find models
from app.config import settings
from app.core.exceptions import AuthServiceBaseException
from app.core.logging_config import setup_logging
from app.db.init_db import run_migrations
from app.middleware.request_logging import RequestLoggingMiddleware
from app.redis.client import close_redis_pool, get_redis_pool
from app.routers.v1.auth import auth_router, jwks_router
from app.routers.v1.internal import router as internal_router
from app.routers.v1.mfa import mfa_router
from app.routers.v1.users import router as users_router
from app.services.jwt_handler import validate_rsa_keys

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application startup and shutdown.

    On startup: configures logging, validates RSA keys, optionally runs Alembic
    migrations (development only), then warms up the Redis connection pool.
    On shutdown: closes the Redis pool cleanly.
    """
    setup_logging()
    logger.info("auth-service starting", extra={"environment": settings.ENVIRONMENT})

    validate_rsa_keys()

    if settings.ENVIRONMENT == "development":
        await run_migrations()

    await get_redis_pool()
    logger.info("auth-service ready")
    yield
    logger.info("auth-service shutting down")
    await close_redis_pool()


app = FastAPI(
    title="Auth Service",
    version="1.0.0",
    lifespan=lifespan,
    # Disable docs in production — internal service, not public-facing
    docs_url="/docs" if settings.ENVIRONMENT == "development" else None,
    redoc_url=None,
)


@app.exception_handler(AuthServiceBaseException)
async def auth_exception_handler(
    _request: Request, exc: AuthServiceBaseException
) -> JSONResponse:
    body: dict = {"error": {"message": exc.message}}
    if exc.detail:
        body["error"]["detail"] = exc.detail
    logger.warning(
        "auth exception",
        extra={"status": exc.status_code, "exc_message": exc.message},
    )
    return JSONResponse(status_code=exc.status_code, content=body)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = []
    for err in exc.errors():
        clean_err = {
            "type": err.get("type"),
            "loc": err.get("loc"),
            "msg": err.get("msg"),
        }
        if "input" in err:
            clean_err["input"] = err["input"]
        errors.append(clean_err)
    return JSONResponse(
        status_code=422,
        content={"error": {"message": "Invalid request data.", "details": errors}},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    _request: Request, exc: Exception
) -> JSONResponse:
    logger.exception("unhandled exception", extra={"exc_type": type(exc).__name__})
    return JSONResponse(
        status_code=500,
        content={"error": {"message": "Internal server error."}},
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)

# /api/v1/* — versioned public endpoints
app.include_router(auth_router, prefix="/api/v1")
app.include_router(mfa_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")

# /internal/* — private service-to-service, never exposed via Gateway or Nginx
app.include_router(internal_router)

# /.well-known/jwks.json — consumed by Gateway and project-service for RS256 verification
app.include_router(jwks_router)


@app.get("/health", tags=["meta"])
async def health() -> dict:
    return {"status": "healthy", "service": "auth-service"}
