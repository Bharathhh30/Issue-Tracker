import uuid

from redis.asyncio import Redis

# Matches the Redis key contract: user:cache:{user_id}  TTL = 5 min
_USER_CACHE_PREFIX = "user:cache"
_USER_CACHE_TTL = 300  # 5 minutes


async def get_username(redis: Redis, user_id: uuid.UUID) -> str | None:
    """Return the cached username for user_id, or None if not in Redis."""
    return await redis.get(f"{_USER_CACHE_PREFIX}:{user_id}")


async def set_username(redis: Redis, user_id: uuid.UUID, username: str) -> None:
    """Store username in Redis with the standard 5-minute TTL."""
    await redis.set(f"{_USER_CACHE_PREFIX}:{user_id}", username, ex=_USER_CACHE_TTL)
