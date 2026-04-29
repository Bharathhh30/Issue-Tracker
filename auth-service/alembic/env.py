"""Alembic migration environment — async engine wired to app.config.settings."""

import asyncio
import os
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Import all models so autogenerate detects the full schema surface
import app.models.platform_role  # noqa: F401, E402
import app.models.refresh_token  # noqa: F401, E402
import app.models.user  # noqa: F401, E402
from app.db.base import Base  # noqa: E402

target_metadata = Base.metadata


def get_url() -> str:
    """Resolve DATABASE_URL from settings, falling back to env var for CI contexts."""
    try:
        from app.config import settings

        return settings.DATABASE_URL
    except Exception:
        # Fallback for bare `alembic` CLI calls outside the app context
        return os.environ.get(
            "DATABASE_URL",
            "postgresql+asyncpg://postgres:postgres@localhost:5432/auth_db",
        )


def run_migrations_offline() -> None:
    """Emit migration SQL to stdout without a live DB connection.

    Used for generating SQL scripts for review or manual application.
    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Execute migrations against an open database connection."""
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Create an async engine and run migrations within an async context."""
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_url()
    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,  # NullPool avoids connection leaks in short-lived CLI runs
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    """Entry point for online migration mode (default Alembic behaviour)."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
