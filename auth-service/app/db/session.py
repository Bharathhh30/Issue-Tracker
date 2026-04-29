"""Async SQLAlchemy engine and session factory for auth_db."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings

# echo=True in development only — avoids noisy SQL logs in staging/production
_engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.ENVIRONMENT == "development",
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,  # drops stale connections before use
    pool_recycle=1800,  # recycle connections older than 30 min — prevents stale connection errors
)

_AsyncSessionLocal = async_sessionmaker(
    _engine,
    class_=AsyncSession,
    expire_on_commit=False,  # keeps ORM objects usable after commit without re-querying
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an AsyncSession for use as a FastAPI dependency.

    The session is automatically closed when the request completes.
    Callers are responsible for committing or rolling back within the session.

    Yields:
        An active AsyncSession bound to auth_db.
    """
    async with _AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
