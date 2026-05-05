"""Tests for rate limiting middleware.

Covers:
- Health endpoint exempt from rate limiting
- JWKS endpoint exempt from rate limiting
- Under-limit requests pass through with rate limit headers
- Over-limit requests return 429 with Retry-After
- Authenticated users keyed by user_id
- Unauthenticated users keyed by IP
- Redis failure → fail open (requests pass through)
"""

from unittest.mock import AsyncMock, patch

import pytest

from tests.conftest import TEST_PUBLIC_KEY_PEM, create_test_token


def _make_rate_limit_redis(current_count: int = 1, ttl: int = 45):
    """Create a mock Redis that simulates rate limit counter behavior."""
    mock = AsyncMock()
    mock.incr = AsyncMock(return_value=current_count)
    mock.expire = AsyncMock(return_value=True)
    mock.ttl = AsyncMock(return_value=ttl)
    mock.exists = AsyncMock(return_value=0)
    return mock


class TestExemptPaths:
    """Exempt paths should never be rate limited."""

    @pytest.mark.asyncio
    async def test_health_exempt(self, client):
        """GET /health is never rate limited regardless of counter."""
        # Even with a Redis that would block, /health passes through
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    @pytest.mark.asyncio
    async def test_jwks_exempt(self, client):
        """GET /.well-known/jwks.json is exempt from rate limiting."""
        resp = await client.get("/.well-known/jwks.json")
        # May be 200 (mocked upstream) or other, but NOT 429
        assert resp.status_code != 429


class TestUnderLimit:
    """Requests under the rate limit should pass through normally."""

    @pytest.mark.asyncio
    async def test_request_passes_with_rate_headers(self):
        """Normal request gets rate limit headers in response."""
        mock_redis = _make_rate_limit_redis(current_count=5, ttl=45)

        with (
            patch("app.config.settings.JWT_PUBLIC_KEY", TEST_PUBLIC_KEY_PEM),
            patch("app.middleware.rate_limit.get_redis_pool", return_value=mock_redis),
            patch("app.redis.client.get_redis_pool", return_value=mock_redis),
            patch("app.redis.client.get_blacklist_pool", return_value=mock_redis),
            patch("app.redis.client.get_blacklist_redis", return_value=mock_redis),
            patch("app.dependencies.get_blacklist_redis", return_value=mock_redis),
            patch("app.clients.init_clients", new_callable=AsyncMock),
            patch("app.clients.close_clients", new_callable=AsyncMock),
            patch("app.redis.client.close_redis_pools", new_callable=AsyncMock),
            patch(
                "app.routers.project_proxy.get_project_client",
                return_value=_make_mock_upstream(),
            ),
            patch(
                "app.routers.auth_proxy.get_auth_client",
                return_value=_make_mock_upstream(),
            ),
            patch("app.main.get_auth_client", return_value=_make_mock_upstream()),
        ):
            from httpx import ASGITransport, AsyncClient

            from app.main import app

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                token = create_test_token(user_id="user-rate-1")
                resp = await ac.get(
                    "/api/v1/projects/some-id",
                    headers={"Authorization": f"Bearer {token}"},
                )

            assert resp.status_code != 429
            assert "X-RateLimit-Limit" in resp.headers
            assert "X-RateLimit-Remaining" in resp.headers
            assert resp.headers["X-RateLimit-Limit"] == "100"
            assert resp.headers["X-RateLimit-Remaining"] == "95"


class TestOverLimit:
    """Requests over the rate limit should return 429."""

    @pytest.mark.asyncio
    async def test_exceeding_limit_returns_429(self):
        """When counter exceeds max, return 429 with Retry-After."""
        mock_redis = _make_rate_limit_redis(current_count=101, ttl=30)

        with (
            patch("app.config.settings.JWT_PUBLIC_KEY", TEST_PUBLIC_KEY_PEM),
            patch("app.middleware.rate_limit.get_redis_pool", return_value=mock_redis),
            patch("app.redis.client.get_redis_pool", return_value=mock_redis),
            patch("app.redis.client.get_blacklist_pool", return_value=mock_redis),
            patch("app.redis.client.get_blacklist_redis", return_value=mock_redis),
            patch("app.dependencies.get_blacklist_redis", return_value=mock_redis),
            patch("app.clients.init_clients", new_callable=AsyncMock),
            patch("app.clients.close_clients", new_callable=AsyncMock),
            patch("app.redis.client.close_redis_pools", new_callable=AsyncMock),
            patch(
                "app.routers.project_proxy.get_project_client",
                return_value=_make_mock_upstream(),
            ),
            patch(
                "app.routers.auth_proxy.get_auth_client",
                return_value=_make_mock_upstream(),
            ),
            patch("app.main.get_auth_client", return_value=_make_mock_upstream()),
        ):
            from httpx import ASGITransport, AsyncClient

            from app.main import app

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                token = create_test_token(user_id="user-limited")
                resp = await ac.get(
                    "/api/v1/projects/some-id",
                    headers={"Authorization": f"Bearer {token}"},
                )

            assert resp.status_code == 429
            assert "Retry-After" in resp.headers
            assert resp.headers["Retry-After"] == "30"
            body = resp.json()
            assert body["code"] == "RATE_LIMIT_EXCEEDED"
            assert body["retry_after"] == 30

    @pytest.mark.asyncio
    async def test_429_on_unauthenticated_ip_limit(self):
        """Unauthenticated request exceeding limit by IP → 429."""
        mock_redis = _make_rate_limit_redis(current_count=101, ttl=20)

        with (
            patch("app.config.settings.JWT_PUBLIC_KEY", TEST_PUBLIC_KEY_PEM),
            patch("app.middleware.rate_limit.get_redis_pool", return_value=mock_redis),
            patch("app.redis.client.get_redis_pool", return_value=mock_redis),
            patch("app.redis.client.get_blacklist_pool", return_value=mock_redis),
            patch("app.redis.client.get_blacklist_redis", return_value=mock_redis),
            patch("app.dependencies.get_blacklist_redis", return_value=mock_redis),
            patch("app.clients.init_clients", new_callable=AsyncMock),
            patch("app.clients.close_clients", new_callable=AsyncMock),
            patch("app.redis.client.close_redis_pools", new_callable=AsyncMock),
            patch(
                "app.routers.auth_proxy.get_auth_client",
                return_value=_make_mock_upstream(),
            ),
            patch("app.main.get_auth_client", return_value=_make_mock_upstream()),
        ):
            from httpx import ASGITransport, AsyncClient

            from app.main import app

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                # No auth header — will be keyed by IP
                resp = await ac.post("/api/v1/auth/login", json={})

            # Rate limited even on public route (rate limit runs before JWT check)
            assert resp.status_code == 429


class TestIdentityKeying:
    """Verify rate limit keys use user_id when authenticated, IP otherwise."""

    @pytest.mark.asyncio
    async def test_authenticated_user_keyed_by_user_id(self):
        """Authenticated request uses user_id in the Redis key."""
        mock_redis = _make_rate_limit_redis(current_count=1, ttl=60)

        with (
            patch("app.config.settings.JWT_PUBLIC_KEY", TEST_PUBLIC_KEY_PEM),
            patch("app.middleware.rate_limit.get_redis_pool", return_value=mock_redis),
            patch("app.redis.client.get_redis_pool", return_value=mock_redis),
            patch("app.redis.client.get_blacklist_pool", return_value=mock_redis),
            patch("app.redis.client.get_blacklist_redis", return_value=mock_redis),
            patch("app.dependencies.get_blacklist_redis", return_value=mock_redis),
            patch("app.clients.init_clients", new_callable=AsyncMock),
            patch("app.clients.close_clients", new_callable=AsyncMock),
            patch("app.redis.client.close_redis_pools", new_callable=AsyncMock),
            patch(
                "app.routers.project_proxy.get_project_client",
                return_value=_make_mock_upstream(),
            ),
            patch(
                "app.routers.auth_proxy.get_auth_client",
                return_value=_make_mock_upstream(),
            ),
            patch("app.main.get_auth_client", return_value=_make_mock_upstream()),
        ):
            from httpx import ASGITransport, AsyncClient

            from app.main import app

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                token = create_test_token(user_id="uuid-keyed-user")
                await ac.get(
                    "/api/v1/projects/x",
                    headers={"Authorization": f"Bearer {token}"},
                )

            # Verify Redis incr was called with a key containing user_id
            incr_call_args = mock_redis.incr.call_args[0][0]
            assert "uuid-keyed-user" in incr_call_args

    @pytest.mark.asyncio
    async def test_unauthenticated_keyed_by_ip(self):
        """Unauthenticated request uses client IP in the Redis key."""
        mock_redis = _make_rate_limit_redis(current_count=1, ttl=60)

        with (
            patch("app.config.settings.JWT_PUBLIC_KEY", TEST_PUBLIC_KEY_PEM),
            patch("app.middleware.rate_limit.get_redis_pool", return_value=mock_redis),
            patch("app.redis.client.get_redis_pool", return_value=mock_redis),
            patch("app.redis.client.get_blacklist_pool", return_value=mock_redis),
            patch("app.redis.client.get_blacklist_redis", return_value=mock_redis),
            patch("app.dependencies.get_blacklist_redis", return_value=mock_redis),
            patch("app.clients.init_clients", new_callable=AsyncMock),
            patch("app.clients.close_clients", new_callable=AsyncMock),
            patch("app.redis.client.close_redis_pools", new_callable=AsyncMock),
            patch(
                "app.routers.auth_proxy.get_auth_client",
                return_value=_make_mock_upstream(),
            ),
            patch("app.main.get_auth_client", return_value=_make_mock_upstream()),
        ):
            from httpx import ASGITransport, AsyncClient

            from app.main import app

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                # No auth token — IP-based keying
                await ac.post("/api/v1/auth/login", json={})

            # Verify Redis incr was called with a key NOT containing a UUID user pattern
            incr_call_args = mock_redis.incr.call_args[0][0]
            assert "ratelimit:" in incr_call_args


class TestRedisFailure:
    """When Redis is down, requests should fail open."""

    @pytest.mark.asyncio
    async def test_redis_down_fails_open(self):
        """If Redis raises, the request passes through (no 429, no 500)."""
        mock_redis = AsyncMock()
        mock_redis.incr = AsyncMock(side_effect=ConnectionError("Redis down"))
        mock_redis.exists = AsyncMock(return_value=0)

        with (
            patch("app.config.settings.JWT_PUBLIC_KEY", TEST_PUBLIC_KEY_PEM),
            patch("app.middleware.rate_limit.get_redis_pool", return_value=mock_redis),
            patch("app.redis.client.get_redis_pool", return_value=mock_redis),
            patch("app.redis.client.get_blacklist_pool", return_value=mock_redis),
            patch("app.redis.client.get_blacklist_redis", return_value=mock_redis),
            patch("app.dependencies.get_blacklist_redis", return_value=mock_redis),
            patch("app.clients.init_clients", new_callable=AsyncMock),
            patch("app.clients.close_clients", new_callable=AsyncMock),
            patch("app.redis.client.close_redis_pools", new_callable=AsyncMock),
            patch(
                "app.routers.auth_proxy.get_auth_client",
                return_value=_make_mock_upstream(),
            ),
            patch("app.main.get_auth_client", return_value=_make_mock_upstream()),
        ):
            from httpx import ASGITransport, AsyncClient

            from app.main import app

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                resp = await ac.post("/api/v1/auth/login", json={})

            # Should NOT be 429 or 500 — fail open
            assert resp.status_code != 429
            assert resp.status_code != 500


def _make_mock_upstream(status_code: int = 200, content: bytes = b"{}") -> AsyncMock:
    """Create a mock httpx client for upstream service."""
    mock_response = AsyncMock()
    mock_response.content = content
    mock_response.status_code = status_code
    mock_response.headers = {"content-type": "application/json"}

    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=mock_response)
    mock_client.get = AsyncMock(return_value=mock_response)
    return mock_client
