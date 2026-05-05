"""Consistent error response schemas for all 4xx/5xx responses from the gateway."""

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Standard error body returned by the gateway for all error responses."""

    detail: str
    code: str | None = None


class RateLimitErrorResponse(ErrorResponse):
    """429 Too Many Requests — rate limit exceeded."""

    detail: str = "Rate limit exceeded. Please slow down."
    code: str = "RATE_LIMIT_EXCEEDED"
    retry_after: int | None = None


class UnauthorizedErrorResponse(ErrorResponse):
    """401 Unauthorized — missing or invalid JWT."""

    detail: str = "Authentication required."
    code: str = "UNAUTHORIZED"


class BadGatewayErrorResponse(ErrorResponse):
    """502 Bad Gateway — upstream service unreachable."""

    detail: str = "Upstream service unavailable."
    code: str = "BAD_GATEWAY"
