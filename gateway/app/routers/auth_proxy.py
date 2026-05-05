"""Proxy router — forwards /api/v1/auth/* to auth-service:8001."""

import httpx
from fastapi import APIRouter, Request, Response

from app.clients import get_auth_client
from app.schemas.errors import BadGatewayErrorResponse

router = APIRouter(tags=["auth-proxy"])


@router.api_route(
    "/auth/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"]
)
async def auth_proxy(path: str, request: Request) -> Response:
    """Forward all /api/v1/auth/* requests to auth-service.

    Streams the response back to the client as-is.
    Returns 502 if auth-service is unreachable.
    """
    client = get_auth_client()

    # Forward the full path, query string, headers, and body
    url = f"/api/v1/auth/{path}"
    if request.url.query:
        url = f"{url}?{request.url.query}"

    headers = dict(request.headers)
    # Remove hop-by-hop headers that must not be forwarded
    for hop_header in ("host", "connection", "transfer-encoding"):
        headers.pop(hop_header, None)

    body = await request.body()

    try:
        upstream_response = await client.request(
            method=request.method,
            url=url,
            headers=headers,
            content=body,
        )
    except httpx.ConnectError:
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
