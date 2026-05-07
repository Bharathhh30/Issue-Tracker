"""Master seed script — runs auth then project seeds in order.

Usage (from repo root):
    python scripts/seed_data/seed_all.py

Both auth-service/.env and project-service/.env must exist.
Run `make install` first to ensure migrations are applied.
"""

# ruff: noqa: E402  — sys.path must be modified before service imports
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "auth-service"))
sys.path.insert(0, str(ROOT / "project-service"))

import os

import dotenv as _dotenv
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Resolve DB URLs — Docker sets AUTH_DATABASE_URL / PROJECT_DATABASE_URL directly.
# Local dev falls back to loading .env files.
AUTH_DB = os.environ.get("AUTH_DATABASE_URL")
PROJECT_DB = os.environ.get("PROJECT_DATABASE_URL")

if not AUTH_DB or not PROJECT_DB:
    # Local dev: load from .env files
    _auth_env = ROOT / "auth-service" / ".env"
    _proj_env = ROOT / "project-service" / ".env"
    if not AUTH_DB:
        _auth_vals = _dotenv.dotenv_values(_auth_env) if _auth_env.exists() else {}
        AUTH_DB = _auth_vals.get("DATABASE_URL", "")
    if not PROJECT_DB:
        _proj_vals = _dotenv.dotenv_values(_proj_env) if _proj_env.exists() else {}
        PROJECT_DB = _proj_vals.get("DATABASE_URL", "")

import importlib.util


def _load(path: Path):
    spec = importlib.util.spec_from_file_location("_mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Inject the resolved URLs as DATABASE_URL so each sub-script can read them
# from os.environ at module load time (their normal local-dev path).
os.environ["DATABASE_URL"] = AUTH_DB
_auth_mod = _load(ROOT / "scripts" / "seed_data" / "seed_auth.py")

os.environ["DATABASE_URL"] = PROJECT_DB
os.environ["AUTH_DATABASE_URL"] = AUTH_DB
os.environ["PROJECT_DATABASE_URL"] = PROJECT_DB
_proj_mod = _load(ROOT / "scripts" / "seed_data" / "seed_project.py")
seed_auth = _auth_mod.seed
seed_project = _proj_mod.seed


async def main() -> None:
    print("\n=== Issue Tracker — Database Seeder ===\n")

    # --- Seed auth_db ---
    print("[1/2] Seeding auth_db...")
    auth_engine = create_async_engine(AUTH_DB, echo=False)
    auth_factory = async_sessionmaker(
        auth_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with auth_factory() as session:
        await seed_auth(session)
    await auth_engine.dispose()

    # --- Seed project_db ---
    print("\n[2/2] Seeding project_db...")
    auth_engine2 = create_async_engine(AUTH_DB, echo=False)
    proj_engine = create_async_engine(PROJECT_DB, echo=False)
    proj_factory = async_sessionmaker(
        proj_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with proj_factory() as session:
        await seed_project(session, auth_engine2)
    await auth_engine2.dispose()
    await proj_engine.dispose()

    print("\n✔  Seeding complete.\n")
    print("  Login credentials for all seeded users:")
    print("  Password : Admin@12345678")
    print("  Admin    : admin@issuetracker.dev")
    print(
        "  Users    : <username>@issuetracker.dev  (e.g. alice.smith@issuetracker.dev)\n"
    )


if __name__ == "__main__":
    asyncio.run(main())
