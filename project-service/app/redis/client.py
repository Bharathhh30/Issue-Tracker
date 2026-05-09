from collections.abc import AsyncGenerator

from redis.asyncio import Redis, from_url

from app.config import get_settings

_redis_pool: Redis | None = None


async def init_redis_pool() -> None:
    global _redis_pool
    _redis_pool = from_url(
        get_settings().REDIS_URL,
        decode_responses=True,
    )


async def close_redis_pool() -> None:
    global _redis_pool
    if _redis_pool is not None:
        await _redis_pool.aclose()
        _redis_pool = None


async def get_redis() -> AsyncGenerator[Redis, None]:
    assert _redis_pool is not None, "Redis pool not initialized"
    yield _redis_pool
