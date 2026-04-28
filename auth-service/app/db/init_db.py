"""Startup database initialisation — development environment only."""

import logging

from alembic import command
from alembic.config import Config

logger = logging.getLogger(__name__)


def run_migrations() -> None:
    """Run pending Alembic migrations to bring auth_db to the latest revision.

    Intended for development startup only. Production databases must be
    migrated manually via `alembic upgrade head` as part of the deploy process
    to allow rollback before traffic is shifted.

    Raises:
        Exception: Re-raises any Alembic error so the service fails fast
                   on startup rather than running against a stale schema.
    """
    logger.info("Running Alembic migrations for auth_db...")
    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")
    logger.info("Migrations complete.")
