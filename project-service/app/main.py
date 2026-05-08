from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.exceptions import ProjectServiceBaseException
from app.redis.client import close_redis_pool, init_redis_pool
from app.routes.v1 import router as v1_router

_settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    await init_redis_pool()
    yield
    await close_redis_pool()


app = FastAPI(
    title="Project Service",
    version="0.1.0",
    lifespan=lifespan,
    redoc_url=None,
)


@app.exception_handler(ProjectServiceBaseException)
async def service_error_handler(
    _request: Request, exc: ProjectServiceBaseException
) -> JSONResponse:
    body: dict = {"error": {"message": exc.message}}
    if exc.detail:
        body["error"]["detail"] = exc.detail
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
        content={
            "error": {
                "message": "Invalid request data.",
                "details": errors,
            }
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    _request: Request, exc: Exception
) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"error": {"message": "Internal server error."}},
    )


app.include_router(v1_router, prefix="/api")


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "healthy"}
