"""Shared test fixtures for the gateway test suite."""

import uuid
import warnings
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest_asyncio
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient
from jose import jwt

# Suppress python-jose utcnow deprecation warnings
warnings.filterwarnings(
    "ignore", message="datetime.datetime.utcnow", category=DeprecationWarning
)

# Generate a test RSA key pair (NOT the production keys)
_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_public_key = _private_key.public_key()

TEST_PRIVATE_KEY_PEM = _private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption(),
).decode()

TEST_PUBLIC_KEY_PEM = _public_key.public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo,
).decode()


def create_test_token(
    user_id: str | None = None,
    email: str = "test@example.com",
    role: str = "USER",
    jti: str | None = None,
    expired: bool = False,
    algorithm: str = "RS256",
    key: str | None = None,
    missing_claims: list[str] | None = None,
) -> str:
    """Create a JWT for testing purposes.

    Args:
        user_id: The `sub` claim. Defaults to a random UUID.
        email: The `email` claim.
        role: The `role` claim.
        jti: The `jti` claim. Defaults to a random UUID.
        expired: If True, set exp in the past.
        algorithm: Signing algorithm (RS256 or HS256 for reject test).
        key: Signing key override. Defaults to test RSA private key.
        missing_claims: List of claim names to omit from the payload.
    """
    now = datetime.now(UTC)
    claims = {
        "sub": user_id or str(uuid.uuid4()),
        "email": email,
        "role": role,
        "jti": jti or str(uuid.uuid4()),
        "iat": now,
        "exp": now + timedelta(seconds=-60 if expired else 900),
    }

    if missing_claims:
        for claim in missing_claims:
            claims.pop(claim, None)

    signing_key = key or TEST_PRIVATE_KEY_PEM
    return jwt.encode(claims, signing_key, algorithm=algorithm)


def _make_mock_httpx_client(
    status_code: int = 200, content: bytes = b"{}"
) -> AsyncMock:
    """Create a mock httpx.AsyncClient that returns a canned response."""
    mock_response = AsyncMock()
    mock_response.content = content
    mock_response.status_code = status_code
    mock_response.headers = {"content-type": "application/json"}

    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=mock_response)
    mock_client.get = AsyncMock(return_value=mock_response)
    return mock_client


# Mock Redis that returns no blacklisted tokens by default
_mock_redis = AsyncMock()
_mock_redis.exists = AsyncMock(return_value=0)

# Mock httpx clients for upstream services
_mock_auth_client = _make_mock_httpx_client(200, b'{"status": "ok"}')
_mock_project_client = _make_mock_httpx_client(200, b'{"status": "ok"}')


@pytest_asyncio.fixture()
async def client():
    """Create an async test client with mocked Redis and httpx upstreams."""
    with (
        patch("app.config.settings.JWT_PUBLIC_KEY", TEST_PUBLIC_KEY_PEM),
        patch("app.redis.client.get_redis_pool", return_value=_mock_redis),
        patch("app.redis.client.get_blacklist_pool", return_value=_mock_redis),
        patch("app.redis.client.get_blacklist_redis", return_value=_mock_redis),
        patch("app.dependencies.get_blacklist_redis", return_value=_mock_redis),
        patch("app.clients.init_clients", new_callable=AsyncMock),
        patch("app.clients.close_clients", new_callable=AsyncMock),
        patch("app.redis.client.close_redis_pools", new_callable=AsyncMock),
        patch("app.routers.auth_proxy.get_auth_client", return_value=_mock_auth_client),
        patch(
            "app.routers.project_proxy.get_project_client",
            return_value=_mock_project_client,
        ),
        patch("app.main.get_auth_client", return_value=_mock_auth_client),
    ):
        from app.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac


@pytest_asyncio.fixture()
async def blacklisted_redis():
    """Return a mock Redis that reports tokens as blacklisted."""
    mock = AsyncMock()
    mock.exists = AsyncMock(return_value=1)
    return mock
