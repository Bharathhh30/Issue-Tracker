"""Shared httpx clients — one per upstream service, created once in lifespan.

Routers import from here to avoid circular imports with main.py.
"""

import httpx

_auth_client: httpx.AsyncClient | None = None
_project_client: httpx.AsyncClient | None = None


def get_auth_client() -> httpx.AsyncClient:
    """Return the shared httpx client for auth-service."""
    if _auth_client is None:  # pragma: no cover
        raise RuntimeError("auth httpx client not initialized — lifespan not running")
    return _auth_client


def get_project_client() -> httpx.AsyncClient:
    """Return the shared httpx client for project-service."""
    if _project_client is None:  # pragma: no cover
        raise RuntimeError(
            "project httpx client not initialized — lifespan not running"
        )
    return _project_client


async def init_clients(auth_url: str, project_url: str) -> None:
    """Create both httpx clients. Called once during lifespan startup."""
    global _auth_client, _project_client
    _auth_client = httpx.AsyncClient(
        base_url=auth_url,
        timeout=httpx.Timeout(10.0),
    )
    _project_client = httpx.AsyncClient(
        base_url=project_url,
        timeout=httpx.Timeout(10.0),
    )


async def close_clients() -> None:
    """Close both httpx clients. Called during lifespan shutdown."""
    global _auth_client, _project_client
    if _auth_client is not None:
        await _auth_client.aclose()
        _auth_client = None
    if _project_client is not None:
        await _project_client.aclose()
        _project_client = None
