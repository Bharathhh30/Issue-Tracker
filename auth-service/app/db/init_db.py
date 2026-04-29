"""Startup database initialisation — development environment only."""

import asyncio
import concurrent.futures
import logging

from alembic import command
from alembic.config import Config

logger = logging.getLogger(__name__)


def _sync_upgrade() -> None:
    """Run `alembic upgrade head` synchronously — intended to be called from a thread."""
    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")


async def run_migrations() -> None:
    """Run pending Alembic migrations to bring auth_db to the latest revision.

    Executes in a thread pool executor so that Alembic's internal
    `asyncio.run()` call gets a fresh event loop instead of conflicting
    with FastAPI's already-running lifespan loop.

    Intended for development startup only. Production databases must be
    migrated manually via `alembic upgrade head` as part of the deploy process
    to allow rollback before traffic is shifted.

    Raises:
        Exception: Re-raises any Alembic error so the service fails fast
                   on startup rather than running against a stale schema.
    """
    logger.info("Running Alembic migrations for auth_db...")
    loop = asyncio.get_running_loop()
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        await loop.run_in_executor(executor, _sync_upgrade)
    logger.info("Migrations complete.")
