"""Async Redis connection pool — singleton per process for auth-service."""

from redis.asyncio import Redis, from_url

from app.config import settings

_redis_pool: Redis | None = None


async def get_redis_pool() -> Redis:
    """Initialise the Redis connection pool on first call and return it.

    Uses a module-level singleton so all requests share one pool.
    Called once at startup via the FastAPI lifespan handler to warm
    the connection before the first request arrives.

    Returns:
        The shared async Redis client connected to REDIS_URL.
    """
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_pool


async def get_redis() -> Redis:
    """FastAPI dependency — return the shared Redis client.

    Returns:
        The active Redis client for the current request.
    """
    return await get_redis_pool()


async def close_redis_pool() -> None:
    """Close the Redis connection pool and reset the singleton.

    Called during test teardown and application shutdown to release
    all connections cleanly.
    """
    global _redis_pool
    if _redis_pool is not None:
        await _redis_pool.aclose()
        _redis_pool = None
