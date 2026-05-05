"""Tests for JWT validation at the gateway layer.

Covers:
- Missing token on protected route → 401
- Expired token → 401
- Malformed token → 401
- HS256 token rejected (algorithm mismatch) → 401
- Missing required claims → 401
- Blacklisted JTI → 401
- Valid token on protected route → passes (proxied)
- Public routes bypass JWT validation
- Header injection (X-User-Id, X-User-Role, X-User-Email)
"""

from unittest.mock import AsyncMock, patch

import pytest

from tests.conftest import create_test_token


class TestPublicRoutes:
    """Public routes should pass through without JWT validation."""

    @pytest.mark.asyncio
    async def test_health_no_auth_required(self, client):
        """GET /health does not require authentication."""
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    @pytest.mark.asyncio
    async def test_login_no_auth_required(self, client):
        """POST /api/v1/auth/login is a public route — no 401 for missing token."""
        resp = await client.post("/api/v1/auth/login", json={})
        # Should NOT be 401 — it's public (proxied to mock upstream)
        assert resp.status_code != 401

    @pytest.mark.asyncio
    async def test_register_no_auth_required(self, client):
        """POST /api/v1/auth/register is a public route."""
        resp = await client.post("/api/v1/auth/register", json={})
        assert resp.status_code != 401

    @pytest.mark.asyncio
    async def test_refresh_no_auth_required(self, client):
        """POST /api/v1/auth/refresh is a public route."""
        resp = await client.post("/api/v1/auth/refresh")
        assert resp.status_code != 401

    @pytest.mark.asyncio
    async def test_password_reset_no_auth_required(self, client):
        """POST /api/v1/auth/password-reset is a public route."""
        resp = await client.post("/api/v1/auth/password-reset", json={})
        assert resp.status_code != 401

    @pytest.mark.asyncio
    async def test_password_reset_confirm_no_auth_required(self, client):
        """POST /api/v1/auth/password-reset/confirm is a public route."""
        resp = await client.post("/api/v1/auth/password-reset/confirm", json={})
        assert resp.status_code != 401

    @pytest.mark.asyncio
    async def test_mfa_challenge_no_auth_required(self, client):
        """POST /api/v1/auth/mfa/challenge is a public route."""
        resp = await client.post("/api/v1/auth/mfa/challenge", json={})
        assert resp.status_code != 401


class TestMissingToken:
    """Protected routes must reject requests without a Bearer token."""

    @pytest.mark.asyncio
    async def test_projects_requires_token(self, client):
        """GET /api/v1/projects/... without token → 401."""
        resp = await client.get("/api/v1/projects/some-id")
        assert resp.status_code == 401
        assert "Authentication required" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_issues_requires_token(self, client):
        """GET /api/v1/issues/... without token → 401."""
        resp = await client.get("/api/v1/issues/some-id")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_users_me_requires_token(self, client):
        """GET /api/v1/users/me without token → 401."""
        resp = await client.get("/api/v1/users/me")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_auth_logout_requires_token(self, client):
        """POST /api/v1/auth/logout without token → 401."""
        resp = await client.post("/api/v1/auth/logout")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_mfa_setup_requires_token(self, client):
        """POST /api/v1/auth/mfa/setup without token → 401."""
        resp = await client.post("/api/v1/auth/mfa/setup")
        assert resp.status_code == 401


class TestExpiredToken:
    """Expired tokens must be rejected with 401."""

    @pytest.mark.asyncio
    async def test_expired_token_rejected(self, client):
        """An expired JWT returns 401."""
        token = create_test_token(expired=True)
        resp = await client.get(
            "/api/v1/projects/some-id",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401
        assert "Invalid or expired" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_expired_token_on_users(self, client):
        """Expired token on /users/me → 401."""
        token = create_test_token(expired=True)
        resp = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401


class TestMalformedToken:
    """Malformed or garbage tokens must return 401."""

    @pytest.mark.asyncio
    async def test_garbage_token_rejected(self, client):
        """A non-JWT string returns 401."""
        resp = await client.get(
            "/api/v1/projects/some-id",
            headers={"Authorization": "Bearer not.a.valid.jwt.at.all"},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_empty_bearer_rejected(self, client):
        """An empty Bearer value returns 401."""
        resp = await client.get(
            "/api/v1/projects/some-id",
            headers={"Authorization": "Bearer "},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_no_bearer_prefix_rejected(self, client):
        """Authorization header without Bearer prefix → 401."""
        token = create_test_token()
        resp = await client.get(
            "/api/v1/projects/some-id",
            headers={"Authorization": token},
        )
        assert resp.status_code == 401


class TestWrongAlgorithm:
    """Tokens signed with HS256 must be rejected — RS256 only."""

    @pytest.mark.asyncio
    async def test_hs256_token_rejected(self, client):
        """A token signed with HS256 is rejected even if claims are valid."""
        token = create_test_token(algorithm="HS256", key="some-symmetric-secret")
        resp = await client.get(
            "/api/v1/projects/some-id",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401


class TestMissingClaims:
    """Tokens with missing required claims must be rejected."""

    @pytest.mark.asyncio
    async def test_missing_sub_claim(self, client):
        """Token without 'sub' claim → 401."""
        token = create_test_token(missing_claims=["sub"])
        resp = await client.get(
            "/api/v1/projects/some-id",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401
        assert "missing required claims" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_missing_jti_claim(self, client):
        """Token without 'jti' claim → 401."""
        token = create_test_token(missing_claims=["jti"])
        resp = await client.get(
            "/api/v1/projects/some-id",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_missing_email_claim(self, client):
        """Token without 'email' claim → 401."""
        token = create_test_token(missing_claims=["email"])
        resp = await client.get(
            "/api/v1/projects/some-id",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_missing_role_claim(self, client):
        """Token without 'role' claim → 401."""
        token = create_test_token(missing_claims=["role"])
        resp = await client.get(
            "/api/v1/projects/some-id",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 401


class TestBlacklistedToken:
    """Tokens that have been revoked (blacklisted) must be rejected."""

    @pytest.mark.asyncio
    async def test_blacklisted_jti_rejected(self, client, blacklisted_redis):
        """A token with a blacklisted JTI returns 401."""
        token = create_test_token()

        with patch(
            "app.dependencies.get_blacklist_redis", return_value=blacklisted_redis
        ):
            resp = await client.get(
                "/api/v1/projects/some-id",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 401
        assert "revoked" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_blacklisted_token_on_issues(self, client, blacklisted_redis):
        """Blacklisted token on /issues route → 401."""
        token = create_test_token()

        with patch(
            "app.dependencies.get_blacklist_redis", return_value=blacklisted_redis
        ):
            resp = await client.get(
                "/api/v1/issues/issue-1",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 401
        assert "revoked" in resp.json()["detail"]


class TestValidToken:
    """Valid tokens on protected routes should pass through to upstream."""

    @pytest.mark.asyncio
    async def test_valid_token_passes_projects(self, client):
        """A valid JWT on /projects is accepted and proxied."""
        token = create_test_token(
            user_id="user-123", email="dev@example.com", role="USER"
        )
        resp = await client.get(
            "/api/v1/projects/proj-1",
            headers={"Authorization": f"Bearer {token}"},
        )
        # Should NOT be 401 — token is valid, proxied to mock upstream
        assert resp.status_code != 401

    @pytest.mark.asyncio
    async def test_valid_token_passes_issues(self, client):
        """A valid JWT on /issues is accepted and proxied."""
        token = create_test_token(
            user_id="user-456", email="dev2@example.com", role="USER"
        )
        resp = await client.get(
            "/api/v1/issues/issue-1",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code != 401

    @pytest.mark.asyncio
    async def test_valid_token_passes_users(self, client):
        """A valid JWT on /users/me is accepted and proxied."""
        token = create_test_token(
            user_id="user-789", email="dev3@example.com", role="USER"
        )
        resp = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code != 401


class TestHeaderInjection:
    """Gateway must inject X-User-* headers into upstream requests."""

    @pytest.mark.asyncio
    async def test_user_headers_injected_on_projects(self, client):
        """Valid token causes X-User-Id, X-User-Role, X-User-Email to be set."""
        token = create_test_token(
            user_id="uuid-abc", email="alice@test.com", role="ADMIN"
        )

        mock_response = AsyncMock()
        mock_response.content = b"{}"
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "application/json"}

        captured_request = AsyncMock(return_value=mock_response)

        with patch("app.routers.project_proxy.get_project_client") as mock_client:
            mock_client.return_value.request = captured_request

            await client.get(
                "/api/v1/projects/proj-1",
                headers={"Authorization": f"Bearer {token}"},
            )

            # Verify the upstream request received the injected headers
            call_kwargs = captured_request.call_args
            forwarded_headers = call_kwargs.kwargs.get("headers", {})
            assert forwarded_headers.get("X-User-Id") == "uuid-abc"
            assert forwarded_headers.get("X-User-Role") == "ADMIN"
            assert forwarded_headers.get("X-User-Email") == "alice@test.com"

    @pytest.mark.asyncio
    async def test_user_headers_injected_on_auth(self, client):
        """Protected auth routes (logout) also get X-User-* headers."""
        token = create_test_token(user_id="uuid-xyz", email="bob@test.com", role="USER")

        mock_response = AsyncMock()
        mock_response.content = b""
        mock_response.status_code = 204
        mock_response.headers = {"content-type": "application/json"}

        captured_request = AsyncMock(return_value=mock_response)

        with patch("app.routers.auth_proxy.get_auth_client") as mock_client:
            mock_client.return_value.request = captured_request

            await client.post(
                "/api/v1/auth/logout",
                headers={"Authorization": f"Bearer {token}"},
            )

            call_kwargs = captured_request.call_args
            forwarded_headers = call_kwargs.kwargs.get("headers", {})
            assert forwarded_headers.get("X-User-Id") == "uuid-xyz"
            assert forwarded_headers.get("X-User-Role") == "USER"
            assert forwarded_headers.get("X-User-Email") == "bob@test.com"

    @pytest.mark.asyncio
    async def test_no_headers_on_public_routes(self, client):
        """Public routes do NOT inject X-User-* headers (no token decoded)."""
        mock_response = AsyncMock()
        mock_response.content = b'{"ok": true}'
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "application/json"}

        captured_request = AsyncMock(return_value=mock_response)

        with patch("app.routers.auth_proxy.get_auth_client") as mock_client:
            mock_client.return_value.request = captured_request

            await client.post("/api/v1/auth/login", json={})

            call_kwargs = captured_request.call_args
            forwarded_headers = call_kwargs.kwargs.get("headers", {})
            # Public route — no user headers injected
            assert "X-User-Id" not in forwarded_headers
            assert "X-User-Role" not in forwarded_headers
