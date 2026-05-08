"""Token lifecycle management — password reset tokens, refresh token rotation, JWT blacklist."""

import hashlib
import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import (
    InvalidOrExpiredRefreshTokenException,
    RevokedRefreshTokenException,
)
from app.repositories.token_repo import TokenRepository

logger = logging.getLogger(__name__)

# ── Password Reset ─────────────────────────────────────────────────────────────


async def store_password_reset_token(user_id: str, redis: object) -> str:
    """Generate a password reset token, store its SHA-256 hash in Redis, return raw token.

    The raw token is returned to the caller (sent to the user via email in production,
    or returned directly in the dev response body for local testing).
    Only the hash is stored — the raw token is never persisted server-side.

    Args:
        user_id: The UUID string of the user requesting the reset.
        redis: The active Redis client.

    Returns:
        The raw reset token string. TTL is PASSWORD_RESET_TOKEN_EXPIRE_SECONDS (900s).
    """
    raw_token = str(uuid.uuid4())
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    await redis.setex(  # type: ignore[union-attr]
        f"auth:pwreset:{token_hash}",
        settings.PASSWORD_RESET_TOKEN_EXPIRE_SECONDS,
        user_id,
    )
    return raw_token


async def consume_password_reset_token(raw_token: str, redis: object) -> str | None:
    """Validate and consume a password reset token (single-use).

    Deletes the key immediately on retrieval so the token cannot be replayed.

    Args:
        raw_token: The raw token string submitted by the user.
        redis: The active Redis client.

    Returns:
        The user_id string if the token is valid, None if expired or not found.
    """
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    key = f"auth:pwreset:{token_hash}"
    user_id = await redis.get(key)  # type: ignore[union-attr]
    if user_id:
        # delete immediately — single-use token, cannot be replayed
        await redis.delete(key)  # type: ignore[union-attr]
    return user_id


# ── Refresh Tokens ─────────────────────────────────────────────────────────────


async def create_refresh_token(
    user_id: uuid.UUID,
    session: AsyncSession,
    redis: object,
    device_info: dict | None = None,
) -> str:
    """Issue a new refresh token and persist its hash to both DB and Redis.

    The DB record is the authoritative source for revocation status.
    Redis mirrors the hash for fast rotation lookups without a DB query.

    Args:
        user_id: UUID of the owning user.
        session: Active AsyncSession — must be within an open transaction context.
        redis: The active Redis client.
        device_info: Optional JSON blob describing the client device.

    Returns:
        The raw refresh token string to be set as an httpOnly Secure cookie.
    """
    raw_token = str(uuid.uuid4())
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    expires_at = datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    repo = TokenRepository(session)
    await repo.create_refresh_token(user_id, token_hash, expires_at, device_info)
    await session.commit()

    ttl_seconds = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600
    await redis.setex(f"auth:refresh:{token_hash}", ttl_seconds, str(user_id))  # type: ignore[union-attr]

    return raw_token


async def rotate_refresh_token(
    old_raw_token: str,
    session: AsyncSession,
    redis: object,
) -> str:
    """Revoke the presented refresh token and issue a new one.

    Rotation strategy: every use of a refresh token produces a new one.
    If a revoked token is presented, all tokens for that user are revoked —
    this detects token theft via the refresh token reuse signal.

    Args:
        old_raw_token: The raw refresh token from the client's cookie.
        session: Active AsyncSession.
        redis: The active Redis client.

    Returns:
        A new raw refresh token string.

    Raises:
        401 Unauthorized — token not found in Redis (expired or already rotated).
        401 Unauthorized — token found in DB but already revoked (possible theft).
    """
    old_hash = hashlib.sha256(old_raw_token.encode()).hexdigest()

    # Fast path: Redis miss means token expired or was already rotated
    user_id_str = await redis.get(f"auth:refresh:{old_hash}")  # type: ignore[union-attr]
    if not user_id_str:
        raise InvalidOrExpiredRefreshTokenException()

    # Authoritative check: DB confirms revocation status
    repo = TokenRepository(session)
    db_token = await repo.get_by_hash(old_hash)
    if not db_token or db_token.revoked_at is not None:
        # Reuse of a revoked token — revoke all sessions as a precaution
        if db_token:
            logger.warning(
                "refresh token reuse detected — revoking all user sessions",
                extra={"user_id": str(db_token.user_id)},
            )
            await repo.revoke_all_for_user(db_token.user_id)
            await session.commit()
        raise RevokedRefreshTokenException()

    # Revoke old token before issuing new one
    await repo.revoke(db_token)
    await redis.delete(f"auth:refresh:{old_hash}")  # type: ignore[union-attr]

    user_id = uuid.UUID(user_id_str)
    return await create_refresh_token(user_id, session, redis)


async def revoke_refresh_token(
    raw_token: str,
    session: AsyncSession,
    redis: object,
) -> None:
    """Revoke a single refresh token on explicit logout.

    Silently ignores tokens that are already expired or revoked — logout
    must always succeed from the client's perspective.

    Args:
        raw_token: The raw refresh token from the client's cookie.
        session: Active AsyncSession.
        redis: The active Redis client.
    """
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    repo = TokenRepository(session)
    db_token = await repo.get_by_hash(token_hash)
    if db_token and db_token.revoked_at is None:
        await repo.revoke(db_token)
        await session.commit()
    await redis.delete(f"auth:refresh:{token_hash}")  # type: ignore[union-attr]


# ── JWT Blacklist ──────────────────────────────────────────────────────────────


async def blacklist_access_token(jti: str, ttl_seconds: int, redis: object) -> None:
    """Add a JWT ID to the Redis blacklist with the token's remaining lifetime as TTL.

    The TTL is set to the token's remaining lifetime so the key expires
    automatically when the token would have expired anyway — no manual cleanup needed.

    Args:
        jti: The JWT ID claim from the access token being invalidated.
        ttl_seconds: Remaining seconds until the token would naturally expire.
        redis: The active Redis client.
    """
    await redis.setex(f"auth:blacklist:{jti}", ttl_seconds, "1")  # type: ignore[union-attr]


async def is_access_token_blacklisted(jti: str, redis: object) -> bool:
    """Check whether a JWT ID has been blacklisted (token revoked on logout).

    Args:
        jti: The JWT ID claim to check.
        redis: The active Redis client.

    Returns:
        True if the token has been blacklisted, False otherwise.
    """
    return await redis.exists(f"auth:blacklist:{jti}") == 1  # type: ignore[union-attr]
