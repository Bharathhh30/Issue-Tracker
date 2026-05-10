"""Proxy router — forwards /api/v1/projects/* and /api/v1/issues/* to project-service:8002."""

import logging

import httpx
from fastapi import APIRouter, Depends, Request, Response

from app.clients import get_project_client
from app.dependencies import TokenPayload, verify_jwt
from app.schemas.errors import BadGatewayErrorResponse

router = APIRouter(tags=["project-proxy"])

logger = logging.getLogger("gateway.project_proxy")


@router.api_route("/projects", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def projects_base_proxy(
    request: Request,
    token_payload: TokenPayload | None = Depends(verify_jwt),
) -> Response:
    """Forward /api/v1/projects (no trailing path) to project-service."""
    return await _proxy("/api/v1/projects", request, token_payload)


@router.api_route(
    "/projects/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"]
)
async def projects_proxy(
    path: str,
    request: Request,
    token_payload: TokenPayload | None = Depends(verify_jwt),
) -> Response:
    """Forward all /api/v1/projects/* requests to project-service."""
    upstream = f"/api/v1/projects/{path}".rstrip("/") or "/api/v1/projects"
    return await _proxy(upstream, request, token_payload)


@router.api_route("/issues", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def issues_base_proxy(
    request: Request,
    token_payload: TokenPayload | None = Depends(verify_jwt),
) -> Response:
    """Forward /api/v1/issues (no trailing path) to project-service."""
    return await _proxy("/api/v1/issues", request, token_payload)


@router.api_route(
    "/issues/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"]
)
async def issues_proxy(
    path: str,
    request: Request,
    token_payload: TokenPayload | None = Depends(verify_jwt),
) -> Response:
    """Forward all /api/v1/issues/* requests to project-service."""
    upstream = f"/api/v1/issues/{path}".rstrip("/") or "/api/v1/issues"
    return await _proxy(upstream, request, token_payload)


async def _proxy(
    url_path: str, request: Request, token_payload: TokenPayload | None
) -> Response:
    """Shared proxy helper — forwards request to project-service with user headers."""
    client = get_project_client()

    url = url_path
    if request.url.query:
        url = f"{url}?{request.url.query}"

    headers = dict(request.headers)
    for hop_header in ("host", "connection", "transfer-encoding"):
        headers.pop(hop_header, None)

    # Inject user identity headers — project routes always require auth
    if token_payload is not None:
        headers["X-User-Id"] = token_payload.user_id
        headers["X-User-Role"] = token_payload.role
        headers["X-User-Email"] = token_payload.email

    body = await request.body()

    # Same cookie-jar isolation fix as auth_proxy — clear accumulated cookies
    # before every upstream request to prevent cross-user session leakage.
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
            "project-service unreachable",
            extra={"upstream": "project-service", "path": url_path},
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
