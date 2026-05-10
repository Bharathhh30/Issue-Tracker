"""Rate limiting middleware — sliding window counter using Redis DB 0.

Strategy:
- Authenticated users → keyed by user_id (extracted from JWT sub claim)
- Unauthenticated users → keyed by client IP (X-Real-IP or remote addr)
- JWT decode is lightweight here (no blacklist check) — just to get user identity
- Exceeding the limit returns 429 with Retry-After header
- /health is always exempt
"""

import logging
import time
from collections.abc import Callable
from typing import Any

from jose import jwt
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.config import settings
from app.redis.client import get_redis_pool

ALGORITHM = "RS256"

logger = logging.getLogger("gateway.rate_limit")

# Paths exempt from rate limiting — health check and JWKS must never be blocked
RATE_LIMIT_EXEMPT_PATHS = {"/health", "/.well-known/jwks.json"}

# Auth paths with tighter rate limit (brute-force protection, replaces Nginx auth_limit)
AUTH_RATE_LIMIT_PATHS = {"/api/v1/auth/login", "/api/v1/auth/register"}


def _extract_user_id_from_token(request: Request) -> str | None:
    """Attempt lightweight JWT decode to extract user_id for rate limit key.

    Does NOT check blacklist or validate expiry strictly — this is only
    for rate limiting identity. Full validation happens in dependencies.py.
    Returns None if no token or decode fails.
    """
    auth_header = request.headers.get("authorization", "")
    if not auth_header.lower().startswith("bearer "):
        return None

    token = auth_header[7:].strip()
    if not token:
        return None

    public_key = settings.JWT_PUBLIC_KEY.replace("\\n", "\n")
    if not public_key.strip():
        return None

    try:
        payload = jwt.decode(
            token,
            public_key,
            algorithms=[ALGORITHM],
            options={"verify_exp": False},  # Don't reject expired for rate-limit keying
        )
        return payload.get("sub")
    except Exception:
        return None


def _get_client_ip(request: Request) -> str:
    """Extract client IP — prefer X-Real-IP (set by ALB) over remote addr."""
    return (
        request.headers.get("X-Real-IP")
        or request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        or (request.client.host if request.client else "unknown")
    )


def _get_window_key(identity: str) -> str:
    """Build the Redis key for the current sliding window."""
    window = int(time.time()) // settings.RATE_LIMIT_WINDOW_SEC
    return f"ratelimit:{identity}:{window}"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window rate limiter backed by Redis DB 0.

    - Authenticated: 100 req/60s per user_id
    - Unauthenticated: 100 req/60s per IP
    - Exempt paths skip entirely
    - Returns 429 with Retry-After header on exceeded limit
    """

    async def dispatch(
        self, request: Request, call_next: Callable[..., Any]
    ) -> Response:
        # Exempt paths bypass rate limiting entirely
        if request.url.path in RATE_LIMIT_EXEMPT_PATHS:
            return await call_next(request)

        # Determine identity: user_id (from JWT) or IP
        user_id = _extract_user_id_from_token(request)
        identity = user_id or _get_client_ip(request)

        # Build Redis key and check counter
        # Auth paths use a tighter limit to prevent brute-force attacks
        is_auth_path = request.url.path in AUTH_RATE_LIMIT_PATHS
        limit = (
            settings.AUTH_RATE_LIMIT_MAX if is_auth_path else settings.RATE_LIMIT_MAX
        )
        key = _get_window_key(f"auth:{identity}" if is_auth_path else identity)

        try:
            redis = await get_redis_pool()
            current_count = await redis.incr(key)

            # Set TTL on first increment (new window)
            if current_count == 1:
                await redis.expire(key, settings.RATE_LIMIT_WINDOW_SEC)

            if current_count > limit:
                # Calculate time remaining in current window for Retry-After
                ttl = await redis.ttl(key)
                retry_after = max(ttl, 1)

                logger.warning(
                    "rate limit exceeded",
                    extra={
                        "identity": identity,
                        "path": request.url.path,
                        "count": current_count,
                        "limit": limit,
                        "retry_after": retry_after,
                    },
                )

                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "Rate limit exceeded. Please slow down.",
                        "code": "RATE_LIMIT_EXCEEDED",
                        "retry_after": retry_after,
                    },
                    headers={"Retry-After": str(retry_after)},
                )
        except Exception:
            # If Redis is down, fail open — allow the request through
            # rather than blocking all traffic
            logger.error(
                "rate limit redis error — failing open",
                extra={"path": request.url.path},
            )

        response = await call_next(request)

        # Add rate limit headers to response for client visibility
        try:
            redis = await get_redis_pool()
            remaining = max(0, settings.RATE_LIMIT_MAX - current_count)
            response.headers["X-RateLimit-Limit"] = str(settings.RATE_LIMIT_MAX)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
        except Exception:
            pass

        return response
