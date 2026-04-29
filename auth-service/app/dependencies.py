"""FastAPI dependencies for JWT extraction and validation."""

from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.redis.client import get_redis
from app.services.jwt_handler import verify_token
from app.services.token_service import is_access_token_blacklisted

bearer_scheme = HTTPBearer()


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    redis: Any = Depends(get_redis),
) -> str:
    """Extract the authenticated user's UUID from a Bearer JWT.

    Also checks the Redis blacklist to reject tokens invalidated by logout.

    Args:
        credentials: The Authorization header parsed by HTTPBearer.
        redis: The active Redis client (injected).

    Returns:
        The `sub` claim (user UUID as string) from the validated token.

    Raises:
        401 Unauthorized — token missing, malformed, expired, invalid signature,
        or token has been revoked (blacklisted after logout).
    """
    try:
        payload = verify_token(credentials.credentials)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )
    if await is_access_token_blacklisted(payload["jti"], redis):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked.",
        )
    return str(payload["sub"])


async def get_current_token_payload(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    redis: Any = Depends(get_redis),
) -> dict:
    """Extract and return the full decoded JWT payload.

    Also checks the Redis blacklist to reject tokens invalidated by logout.
    Used by endpoints that need more than just the user ID — e.g. logout
    needs the `jti` and `exp` claims to blacklist the token correctly.

    Args:
        credentials: The Authorization header parsed by HTTPBearer.
        redis: The active Redis client (injected).

    Returns:
        The full decoded claims dict (sub, email, role, jti, iat, exp).

    Raises:
        401 Unauthorized — token missing, malformed, expired, invalid signature,
        or token has been revoked (blacklisted after logout).
    """
    try:
        payload = verify_token(credentials.credentials)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )
    if await is_access_token_blacklisted(payload["jti"], redis):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked.",
        )
    return payload
