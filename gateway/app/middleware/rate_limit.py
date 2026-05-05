"""Rate limiting middleware — sliding window counter using Redis DB 0.

NOTE: Full implementation is in a follow-up issue (GW-02).
This stub wires the middleware into the app without enforcing limits,
so the lifespan and request pipeline are correct from day one.
"""

from collections.abc import Callable
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

# Paths exempt from rate limiting — health check must never be blocked
RATE_LIMIT_EXEMPT_PATHS = {"/health"}


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window rate limiter backed by Redis DB 0.

    Current status: stub — passes all requests through.
    GW-02 will implement the Redis INCR/EXPIRE sliding window logic
    and return 429 when the limit is exceeded.
    """

    async def dispatch(
        self, request: Request, call_next: Callable[..., Any]
    ) -> Response:
        # Exempt paths bypass rate limiting entirely
        if request.url.path in RATE_LIMIT_EXEMPT_PATHS:
            return await call_next(request)

        # TODO (GW-02): implement sliding window check
        # key = f"ratelimit:{user_id_or_ip}:{window_timestamp}"
        # if await redis.incr(key) > settings.RATE_LIMIT_MAX: return 429

        return await call_next(request)
