import os
import warnings

import pytest_asyncio
from dotenv import load_dotenv
from httpx import ASGITransport, AsyncClient
from redis.asyncio import from_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models.platform_role  # noqa: F401
import app.models.refresh_token  # noqa: F401
import app.models.user  # noqa: F401
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.redis.client import close_redis_pool, get_redis

load_dotenv("auth-service/.env.test", override=True)  # tried from repo root
load_dotenv(".env.test", override=True)  # tried from auth-service/ dir (pytest cwd)

# python-jose 3.3.0 uses datetime.utcnow() internally — suppress until library is updated
warnings.filterwarnings(
    "ignore", message="datetime.datetime.utcnow", category=DeprecationWarning
)

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/auth_test",
)
TEST_REDIS_URL = os.environ.get("TEST_REDIS_URL", "redis://127.0.0.1:6379/9")


@pytest_asyncio.fixture(scope="function")
async def db_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # Seed required lookup data
    async_session = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session() as session:
        from sqlalchemy import text

        await session.execute(
            text(
                "INSERT INTO platform_roles (code, label) VALUES "
                "('USER', 'User'), ('ADMIN', 'Administrator') "
                "ON CONFLICT (code) DO NOTHING"
            )
        )
        await session.commit()
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(db_engine):
    async_session = async_sessionmaker(
        db_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture(scope="function")
async def redis_client():
    client = from_url(TEST_REDIS_URL, decode_responses=True)
    yield client
    await client.flushdb()
    await client.aclose()


@pytest_asyncio.fixture(scope="function")
async def client(db_session, redis_client):
    async def override_get_db():
        yield db_session

    async def override_get_redis():
        return redis_client

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis] = override_get_redis
    await close_redis_pool()  # reset singleton so no stale loop reference
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac
    app.dependency_overrides.clear()
    app.dependency_overrides.clear()
