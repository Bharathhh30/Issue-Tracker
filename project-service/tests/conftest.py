import pytest
from httpx import ASGITransport, AsyncClient
from jose import jwt

from app.config import Settings, get_settings
from app.db.session import get_db
from app.dependencies.auth import CurrentUser, get_current_user
from app.main import app

import os
import uuid
from datetime import datetime, timezone
from dataclasses import dataclass
from unittest.mock import AsyncMock

# --- Set required env vars BEFORE any app imports ---
# app.db.session calls get_settings() at module level to create the engine.
# These placeholders satisfy pydantic-settings validation.
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_public_key = _private_key.public_key()

TEST_PRIVATE_PEM = _private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption(),
).decode()

TEST_PUBLIC_PEM = _public_key.public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo,
).decode()

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("JWT_PUBLIC_KEY", TEST_PUBLIC_PEM)
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/9")


# ---------------------------------------------------------------------------
# Fixed test IDs
# ---------------------------------------------------------------------------
TEST_USER_ID = uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
TEST_PROJECT_ID = uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
TEST_ROLE_ID = uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccccccc")
TEST_MEMBER_ID = uuid.UUID("dddddddd-dddd-dddd-dddd-dddddddddddd")
OTHER_USER_ID = uuid.UUID("eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee")

NOW = datetime(2025, 6, 1, 12, 0, 0, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Settings override
# ---------------------------------------------------------------------------
def _test_settings() -> Settings:
    return Settings(
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        REDIS_URL="redis://localhost:6379/9",
        JWT_PUBLIC_KEY=TEST_PUBLIC_PEM,
        JWT_ALGORITHM="RS256",
        AUTH_SERVICE_URL="http://localhost:8001",
        PROJECT_SERVICE_PORT=8002,
    )


# ---------------------------------------------------------------------------
# Token factory
# ---------------------------------------------------------------------------
@pytest.fixture()
def make_token():
    """Return a factory that creates a signed JWT for the given user."""

    def _make(
        user_id: uuid.UUID = TEST_USER_ID,
        role: str = "USER",
        expire_seconds: int = 900,
    ) -> str:
        payload = {
            "user_id": str(user_id),
            "role": role,
            "iat": datetime.now(tz=timezone.utc),
            "exp": datetime(2099, 1, 1, tzinfo=timezone.utc),
        }
        return jwt.encode(payload, TEST_PRIVATE_PEM, algorithm="RS256")

    return _make


# ---------------------------------------------------------------------------
# Stub ORM objects (behave like SQLAlchemy model instances for from_attributes)
# ---------------------------------------------------------------------------
@dataclass
class StubProjectRole:
    id: uuid.UUID = TEST_ROLE_ID
    code: str = "PROJECT_MANAGER"
    label: str = "Project Manager"
    project_id: uuid.UUID | None = None


@dataclass
class StubProject:
    id: uuid.UUID = TEST_PROJECT_ID
    name: str = "My Project"
    description: str | None = "A test project"
    key_prefix: str = "MP"
    issue_seq: int = 0
    owner_id: uuid.UUID = TEST_USER_ID
    is_archived: bool = False
    created_at: datetime = NOW
    updated_at: datetime = NOW


@dataclass
class StubProjectMember:
    id: uuid.UUID = TEST_MEMBER_ID
    project_id: uuid.UUID = TEST_PROJECT_ID
    user_id: uuid.UUID = OTHER_USER_ID
    role_id: uuid.UUID = TEST_ROLE_ID
    joined_at: datetime = NOW
    role: StubProjectRole = None  # type: ignore[assignment]

    def __post_init__(self):
        if self.role is None:
            self.role = StubProjectRole()


# ---------------------------------------------------------------------------
# Authenticated client (get_current_user overridden)
# ---------------------------------------------------------------------------
@pytest.fixture()
async def client():
    """AsyncClient with auth + DB dependencies overridden."""
    mock_session = AsyncMock()

    app.dependency_overrides[get_settings] = _test_settings
    app.dependency_overrides[get_db] = lambda: mock_session
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(
        id=TEST_USER_ID,
        role="USER",
    )

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Unauthenticated client (real auth flow — no get_current_user override)
# ---------------------------------------------------------------------------
@pytest.fixture()
async def unauthed_client():
    """AsyncClient WITHOUT auth override — exercises real JWT validation."""
    mock_session = AsyncMock()

    app.dependency_overrides[get_settings] = _test_settings
    app.dependency_overrides[get_db] = lambda: mock_session

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()
