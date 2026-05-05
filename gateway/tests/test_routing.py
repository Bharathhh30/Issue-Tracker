"""Tests for proxy routing, request forwarding, and error handling.

Covers:
- Auth routes (/auth/*, /users/*) forward to auth-service
- Project routes (/projects/*, /issues/*) forward to project-service
- Query params, body, and HTTP method are preserved
- Upstream downtime returns 502
- /internal/* routes are not exposed via gateway
- JWKS proxy returns 502 on upstream failure
"""

from unittest.mock import AsyncMock, patch

import httpx
import pytest

from tests.conftest import create_test_token


class TestAuthServiceRouting:
    """Requests to /auth/* and /users/* must route to auth-service."""

    @pytest.mark.asyncio
    async def test_login_routes_to_auth_service(self, client):
        """POST /api/v1/auth/login is forwarded to auth-service."""
        mock_response = AsyncMock()
        mock_response.content = b'{"access_token": "tok"}'
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "application/json"}

        captured = AsyncMock(return_value=mock_response)

        with patch("app.routers.auth_proxy.get_auth_client") as mock_client:
            mock_client.return_value.request = captured

            resp = await client.post(
                "/api/v1/auth/login",
                json={"email": "a@b.com", "password": "secret"},
            )

        assert resp.status_code == 200
        # Verify it was forwarded to correct path
        call_kwargs = captured.call_args.kwargs
        assert "/api/v1/auth/login" in call_kwargs["url"]
        assert call_kwargs["method"] == "POST"

    @pytest.mark.asyncio
    async def test_users_me_routes_to_auth_service(self, client):
        """GET /api/v1/users/me forwards to auth-service."""
        token = create_test_token(user_id="user-1")

        mock_response = AsyncMock()
        mock_response.content = b'{"id": "user-1", "email": "x@y.com"}'
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "application/json"}

        captured = AsyncMock(return_value=mock_response)

        with patch("app.routers.auth_proxy.get_auth_client") as mock_client:
            mock_client.return_value.request = captured

            resp = await client.get(
                "/api/v1/users/me",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 200
        call_kwargs = captured.call_args.kwargs
        assert "/api/v1/users/me" in call_kwargs["url"]

    @pytest.mark.asyncio
    async def test_register_routes_to_auth_service(self, client):
        """POST /api/v1/auth/register is forwarded to auth-service."""
        mock_response = AsyncMock()
        mock_response.content = b'{"id": "new-user"}'
        mock_response.status_code = 201
        mock_response.headers = {"content-type": "application/json"}

        captured = AsyncMock(return_value=mock_response)

        with patch("app.routers.auth_proxy.get_auth_client") as mock_client:
            mock_client.return_value.request = captured

            resp = await client.post(
                "/api/v1/auth/register",
                json={"email": "new@test.com", "password": "Str0ng!"},
            )

        assert resp.status_code == 201
        call_kwargs = captured.call_args.kwargs
        assert "/api/v1/auth/register" in call_kwargs["url"]


class TestProjectServiceRouting:
    """Requests to /projects/* and /issues/* must route to project-service."""

    @pytest.mark.asyncio
    async def test_projects_route_to_project_service(self, client):
        """GET /api/v1/projects/abc forwards to project-service."""
        token = create_test_token(user_id="user-2")

        mock_response = AsyncMock()
        mock_response.content = b'{"id": "abc", "name": "My Project"}'
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "application/json"}

        captured = AsyncMock(return_value=mock_response)

        with patch("app.routers.project_proxy.get_project_client") as mock_client:
            mock_client.return_value.request = captured

            resp = await client.get(
                "/api/v1/projects/abc",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 200
        call_kwargs = captured.call_args.kwargs
        assert "/api/v1/projects/abc" in call_kwargs["url"]

    @pytest.mark.asyncio
    async def test_issues_route_to_project_service(self, client):
        """GET /api/v1/issues/BE-42 forwards to project-service."""
        token = create_test_token(user_id="user-3")

        mock_response = AsyncMock()
        mock_response.content = b'{"key": "BE-42"}'
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "application/json"}

        captured = AsyncMock(return_value=mock_response)

        with patch("app.routers.project_proxy.get_project_client") as mock_client:
            mock_client.return_value.request = captured

            resp = await client.get(
                "/api/v1/issues/BE-42",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 200
        call_kwargs = captured.call_args.kwargs
        assert "/api/v1/issues/BE-42" in call_kwargs["url"]

    @pytest.mark.asyncio
    async def test_create_project_uses_post(self, client):
        """POST /api/v1/projects/ forwards with POST method."""
        token = create_test_token(user_id="user-4")

        mock_response = AsyncMock()
        mock_response.content = b'{"id": "new-proj"}'
        mock_response.status_code = 201
        mock_response.headers = {"content-type": "application/json"}

        captured = AsyncMock(return_value=mock_response)

        with patch("app.routers.project_proxy.get_project_client") as mock_client:
            mock_client.return_value.request = captured

            resp = await client.post(
                "/api/v1/projects/",
                json={"name": "New Project"},
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 201
        call_kwargs = captured.call_args.kwargs
        assert call_kwargs["method"] == "POST"


class TestRequestForwarding:
    """Gateway must preserve method, body, query params, and headers."""

    @pytest.mark.asyncio
    async def test_query_params_forwarded(self, client):
        """Query parameters are passed to upstream service."""
        token = create_test_token(user_id="user-5")

        mock_response = AsyncMock()
        mock_response.content = b'{"items": []}'
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "application/json"}

        captured = AsyncMock(return_value=mock_response)

        with patch("app.routers.project_proxy.get_project_client") as mock_client:
            mock_client.return_value.request = captured

            await client.get(
                "/api/v1/projects/list?page=2&limit=10&status=active",
                headers={"Authorization": f"Bearer {token}"},
            )

        call_kwargs = captured.call_args.kwargs
        assert "page=2" in call_kwargs["url"]
        assert "limit=10" in call_kwargs["url"]
        assert "status=active" in call_kwargs["url"]

    @pytest.mark.asyncio
    async def test_request_body_forwarded(self, client):
        """Request body is forwarded to upstream."""
        token = create_test_token(user_id="user-6")

        mock_response = AsyncMock()
        mock_response.content = b'{"id": "issue-1"}'
        mock_response.status_code = 201
        mock_response.headers = {"content-type": "application/json"}

        captured = AsyncMock(return_value=mock_response)

        with patch("app.routers.project_proxy.get_project_client") as mock_client:
            mock_client.return_value.request = captured

            await client.post(
                "/api/v1/issues/create",
                json={"title": "Bug fix", "priority": "HIGH"},
                headers={"Authorization": f"Bearer {token}"},
            )

        call_kwargs = captured.call_args.kwargs
        body = call_kwargs["content"]
        assert b"Bug fix" in body
        assert b"HIGH" in body

    @pytest.mark.asyncio
    async def test_put_method_forwarded(self, client):
        """PUT method is forwarded correctly."""
        token = create_test_token(user_id="user-7")

        mock_response = AsyncMock()
        mock_response.content = b'{"updated": true}'
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "application/json"}

        captured = AsyncMock(return_value=mock_response)

        with patch("app.routers.project_proxy.get_project_client") as mock_client:
            mock_client.return_value.request = captured

            await client.put(
                "/api/v1/projects/abc",
                json={"name": "Renamed"},
                headers={"Authorization": f"Bearer {token}"},
            )

        call_kwargs = captured.call_args.kwargs
        assert call_kwargs["method"] == "PUT"

    @pytest.mark.asyncio
    async def test_delete_method_forwarded(self, client):
        """DELETE method is forwarded correctly."""
        token = create_test_token(user_id="user-8")

        mock_response = AsyncMock()
        mock_response.content = b""
        mock_response.status_code = 204
        mock_response.headers = {"content-type": "application/json"}

        captured = AsyncMock(return_value=mock_response)

        with patch("app.routers.project_proxy.get_project_client") as mock_client:
            mock_client.return_value.request = captured

            await client.delete(
                "/api/v1/projects/abc",
                headers={"Authorization": f"Bearer {token}"},
            )

        call_kwargs = captured.call_args.kwargs
        assert call_kwargs["method"] == "DELETE"

    @pytest.mark.asyncio
    async def test_patch_method_forwarded(self, client):
        """PATCH method is forwarded correctly."""
        token = create_test_token(user_id="user-9")

        mock_response = AsyncMock()
        mock_response.content = b'{"status": "IN_PROGRESS"}'
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "application/json"}

        captured = AsyncMock(return_value=mock_response)

        with patch("app.routers.project_proxy.get_project_client") as mock_client:
            mock_client.return_value.request = captured

            await client.patch(
                "/api/v1/issues/BE-1",
                json={"status": "IN_PROGRESS"},
                headers={"Authorization": f"Bearer {token}"},
            )

        call_kwargs = captured.call_args.kwargs
        assert call_kwargs["method"] == "PATCH"

    @pytest.mark.asyncio
    async def test_hop_by_hop_headers_stripped(self, client):
        """Hop-by-hop headers (host, connection) are NOT forwarded."""
        token = create_test_token(user_id="user-10")

        mock_response = AsyncMock()
        mock_response.content = b"{}"
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "application/json"}

        captured = AsyncMock(return_value=mock_response)

        with patch("app.routers.project_proxy.get_project_client") as mock_client:
            mock_client.return_value.request = captured

            await client.get(
                "/api/v1/projects/x",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Connection": "keep-alive",
                },
            )

        call_kwargs = captured.call_args.kwargs
        forwarded_headers = call_kwargs["headers"]
        assert "host" not in forwarded_headers
        assert "connection" not in forwarded_headers


class TestUpstreamDowntime:
    """Upstream service failures must return 502 Bad Gateway."""

    @pytest.mark.asyncio
    async def test_auth_service_down_returns_502(self, client):
        """ConnectError to auth-service returns 502."""
        with patch("app.routers.auth_proxy.get_auth_client") as mock_client:
            mock_client.return_value.request = AsyncMock(
                side_effect=httpx.ConnectError("Connection refused")
            )

            resp = await client.post("/api/v1/auth/login", json={})

        assert resp.status_code == 502
        body = resp.json()
        assert body["code"] == "BAD_GATEWAY"
        assert "Upstream" in body["detail"]

    @pytest.mark.asyncio
    async def test_project_service_down_returns_502(self, client):
        """ConnectError to project-service returns 502."""
        token = create_test_token(user_id="user-11")

        with patch("app.routers.project_proxy.get_project_client") as mock_client:
            mock_client.return_value.request = AsyncMock(
                side_effect=httpx.ConnectError("Connection refused")
            )

            resp = await client.get(
                "/api/v1/projects/abc",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 502
        body = resp.json()
        assert body["code"] == "BAD_GATEWAY"

    @pytest.mark.asyncio
    async def test_jwks_upstream_down_returns_502(self, client):
        """JWKS proxy returns 502 when auth-service is unreachable."""
        with patch("app.main.get_auth_client") as mock_client:
            mock_client.return_value.get = AsyncMock(
                side_effect=httpx.ConnectError("Connection refused")
            )

            resp = await client.get("/.well-known/jwks.json")

        assert resp.status_code == 502
        body = resp.json()
        assert body["code"] == "BAD_GATEWAY"


class TestInternalRoutesBlocked:
    """/internal/* endpoints must NOT be accessible via the gateway."""

    @pytest.mark.asyncio
    async def test_internal_users_not_exposed(self, client):
        """GET /internal/users/uuid should return 404 — no route mounted."""
        token = create_test_token(user_id="user-12")
        resp = await client.get(
            "/internal/users/some-uuid",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_internal_users_batch_not_exposed(self, client):
        """POST /internal/users/batch should return 404."""
        token = create_test_token(user_id="user-13")
        resp = await client.post(
            "/internal/users/batch",
            json={"ids": ["uuid-1"]},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_api_v1_internal_not_exposed(self, client):
        """/api/v1/internal/* should also return 404."""
        token = create_test_token(user_id="user-14")
        resp = await client.get(
            "/api/v1/internal/users/some-uuid",
            headers={"Authorization": f"Bearer {token}"},
        )
        # No route matches — auth router only handles /auth/* and /users/*
        # but /internal/users/ does NOT match /users/ prefix under /api/v1
        assert resp.status_code != 200
