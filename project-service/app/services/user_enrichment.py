import logging
import uuid

from redis.asyncio import Redis

from app.clients.auth_client import fetch_users_batch
from app.config import Settings
from app.redis.user_cache import get_username, set_username

logger = logging.getLogger(__name__)

_BATCH_MAX = 50  # auth-service enforces max 50 IDs per batch call


async def resolve_usernames(
    user_ids: set[uuid.UUID],
    redis: Redis,
    settings: Settings,
) -> dict[uuid.UUID, str | None]:
    """Resolve display usernames for a set of user UUIDs.

    Strategy:
        1. For each UUID, try Redis first (key: user:cache:{user_id}).
        2. Collect cache misses.
        3. Fetch misses from auth-service in chunks of up to 50 (POST /internal/users/batch).
        4. Populate Redis for every fetched username (TTL 5 min).
        5. Return a dict mapping every input UUID -> username (None if unresolvable).

    Failures from auth-service are caught and logged; those UUIDs get None
    so the caller can still return a valid (if partially enriched) response.
    """
    if not user_ids:
        return {}

    result: dict[uuid.UUID, str | None] = {}
    misses: list[uuid.UUID] = []

    # Step 1 — Redis lookup
    for uid in user_ids:
        cached = await get_username(redis, uid)
        if cached is not None:
            result[uid] = cached
        else:
            misses.append(uid)

    if not misses:
        return result

    # Step 2 & 3 — Batch-fetch from auth-service for cache misses
    try:
        fetched: dict[str, str] = {}
        for i in range(0, len(misses), _BATCH_MAX):
            chunk = misses[i : i + _BATCH_MAX]
            chunk_result = await fetch_users_batch(chunk, settings)
            fetched.update(chunk_result)

        # Step 4 — Populate Redis and build final result
        for uid in misses:
            username = fetched.get(str(uid))
            result[uid] = username
            if username is not None:
                await set_username(redis, uid, username)

    except Exception:
        logger.warning(
            "Could not fetch usernames from auth-service; returning None for misses.",
            exc_info=True,
        )
        for uid in misses:
            result.setdefault(uid, None)

    return result
