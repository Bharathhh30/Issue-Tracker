"""Request ID middleware — injects X-Request-ID header for distributed tracing."""

import uuid
from collections.abc import Callable
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Inject a unique X-Request-ID into every request and response.

    If the client sends an X-Request-ID header it is preserved; otherwise
    a new UUID4 is generated. Downstream services receive the ID via the
    forwarded headers, enabling end-to-end tracing across services.
    """

    async def dispatch(
        self, request: Request, call_next: Callable[..., Any]
    ) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())

        # Store on request state so routers/dependencies can read it
        request.state.request_id = request_id

        response: Response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
