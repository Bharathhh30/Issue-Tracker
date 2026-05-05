"""Async Redis connection pools — one pool per logical database."""

from redis.asyncio import Redis, from_url

from app.config import settings

# DB 0 — gateway owns this (rate limiting)
_redis_pool: Redis | None = None

# DB 1 — auth-service owns this; gateway reads blacklist only
_blacklist_pool: Redis | None = None


async def get_redis_pool() -> Redis:
    """Initialise the DB 0 connection pool on first call and return it.

    Used for rate limiting keys owned by the gateway.
    """
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_pool


async def get_blacklist_pool() -> Redis:
    """Initialise the DB 1 (auth blacklist) pool on first call and return it.

    Gateway only reads from this pool — never writes.
    Written exclusively by auth-service on logout.
    """
    global _blacklist_pool
    if _blacklist_pool is None:
        _blacklist_pool = from_url(settings.REDIS_BLACKLIST_URL, decode_responses=True)
    return _blacklist_pool


async def get_redis() -> Redis:
    """FastAPI dependency — return the DB 0 Redis client."""
    return await get_redis_pool()


async def get_blacklist_redis() -> Redis:
    """FastAPI dependency — return the DB 1 blacklist Redis client (read-only usage)."""
    return await get_blacklist_pool()


async def close_redis_pools() -> None:
    """Close both Redis pools and reset singletons.

    Called during application shutdown via the lifespan handler.
    """
    global _redis_pool, _blacklist_pool
    if _redis_pool is not None:
        await _redis_pool.aclose()
        _redis_pool = None
    if _blacklist_pool is not None:
        await _blacklist_pool.aclose()
        _blacklist_pool = None
