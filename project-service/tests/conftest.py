import os
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from dotenv import load_dotenv
from httpx import ASGITransport, AsyncClient
from jose import jwt

from app.config import Settings, get_settings
from app.db.session import get_db
from app.dependencies.auth import CurrentUser, get_current_user
from app.main import app
from app.redis.client import get_redis

load_dotenv(".env.test", override=True)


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

# JWT_PUBLIC_KEY must be overridden at runtime since it's generated per test run
os.environ["JWT_PUBLIC_KEY"] = TEST_PUBLIC_PEM


# ---------------------------------------------------------------------------
# Fixed test IDs
# ---------------------------------------------------------------------------
TEST_USER_ID = uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
TEST_PROJECT_ID = uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
TEST_ROLE_ID = uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccccccc")
TEST_MEMBER_ID = uuid.UUID("dddddddd-dddd-dddd-dddd-dddddddddddd")
OTHER_USER_ID = uuid.UUID("eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee")

NOW = datetime(2025, 6, 1, 12, 0, 0, tzinfo=UTC)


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
        expire_seconds: int = 900,
    ) -> str:
        payload = {
            "sub": str(user_id),
            "iat": datetime.now(tz=UTC),
            "exp": datetime(2099, 1, 1, tzinfo=UTC),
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
    can_write_issues: bool = True
    can_manage_members: bool = True
    can_delete_project: bool = True


@dataclass
class StubProject:
    id: uuid.UUID = TEST_PROJECT_ID
    name: str = "My Project"
    description: str | None = "A test project"
    key_prefix: str = "MP"
    issue_seq: int = 0
    owner_id: uuid.UUID = TEST_USER_ID
    is_deleted: bool = False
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
async def _override_get_redis():
    """Yield a mock Redis that always returns a cache hit (no auth-service calls)."""
    mock = AsyncMock()
    mock.get = AsyncMock(return_value="testuser")
    mock.set = AsyncMock()
    yield mock


@pytest.fixture()
async def client():
    """AsyncClient with auth + DB + Redis dependencies overridden."""
    mock_session = AsyncMock()

    app.dependency_overrides[get_settings] = _test_settings
    app.dependency_overrides[get_db] = lambda: mock_session
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(
        id=TEST_USER_ID,
    )
    app.dependency_overrides[get_redis] = _override_get_redis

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
    app.dependency_overrides[get_redis] = _override_get_redis

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()
