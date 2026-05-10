"""Proxy router — forwards /api/v1/auth/* and /api/v1/users/* to auth-service:8001."""

import logging

import httpx
from fastapi import APIRouter, Depends, Request, Response

from app.clients import get_auth_client
from app.dependencies import TokenPayload, verify_jwt
from app.schemas.errors import BadGatewayErrorResponse

router = APIRouter(tags=["auth-proxy"])

logger = logging.getLogger("gateway.auth_proxy")


@router.api_route(
    "/auth/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"]
)
async def auth_proxy(
    path: str,
    request: Request,
    token_payload: TokenPayload | None = Depends(verify_jwt),
) -> Response:
    """Forward all /api/v1/auth/* requests to auth-service.

    Public auth routes (login, register, refresh, etc.) skip JWT validation.
    Protected auth routes (logout, mfa/setup) require a valid token.
    Returns 502 if auth-service is unreachable.
    """
    upstream = f"/api/v1/auth/{path}".rstrip("/") or "/api/v1/auth"
    return await _forward_to_auth(upstream, request, token_payload)


@router.api_route("/users", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def users_base_proxy(
    request: Request,
    token_payload: TokenPayload | None = Depends(verify_jwt),
) -> Response:
    """Forward /api/v1/users (no trailing path) to auth-service."""
    return await _forward_to_auth("/api/v1/users", request, token_payload)


@router.api_route(
    "/users/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"]
)
async def users_proxy(
    path: str,
    request: Request,
    token_payload: TokenPayload | None = Depends(verify_jwt),
) -> Response:
    """Forward all /api/v1/users/* requests to auth-service.

    All user profile routes require authentication.
    """
    upstream = f"/api/v1/users/{path}".rstrip("/") or "/api/v1/users"
    return await _forward_to_auth(upstream, request, token_payload)


async def _forward_to_auth(
    url_path: str, request: Request, token_payload: TokenPayload | None
) -> Response:
    """Shared proxy helper — forwards request to auth-service with user headers."""
    client = get_auth_client()

    url = url_path
    if request.url.query:
        url = f"{url}?{request.url.query}"

    headers = dict(request.headers)
    # Remove hop-by-hop headers that must not be forwarded
    for hop_header in ("host", "connection", "transfer-encoding"):
        headers.pop(hop_header, None)

    # Inject user identity headers if authenticated
    if token_payload is not None:
        headers["X-User-Id"] = token_payload.user_id
        headers["X-User-Role"] = token_payload.role
        headers["X-User-Email"] = token_payload.email

    body = await request.body()

    # The client is shared across all requests. httpx automatically accumulates
    # Set-Cookie headers from upstream responses into client.cookies and resends
    # them on the next request — leaking one user's session to another user.
    # Clear the jar before every request so only the caller's own Cookie header
    # (already captured in `headers` above) is forwarded to auth-service.
    client.cookies.clear()

    try:
        upstream_response = await client.request(
            method=request.method,
            url=url,
            headers=headers,
            content=body,
        )
    except httpx.ConnectError:
        logger.error(
            "auth-service unreachable",
            extra={"upstream": "auth-service", "path": url_path},
        )
        error = BadGatewayErrorResponse()
        return Response(
            content=error.model_dump_json(),
            status_code=502,
            media_type="application/json",
        )

    return Response(
        content=upstream_response.content,
        status_code=upstream_response.status_code,
        headers=dict(upstream_response.headers),
        media_type=upstream_response.headers.get("content-type"),
    )
