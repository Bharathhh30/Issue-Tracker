"""Seed project_db with projects, members, issues, tags, and comments.

Run from repo root:
    python scripts/seed_data/seed_project.py

Requires:
  - auth-service/.env  (to read user IDs from auth_db)
  - project-service/.env  (DATABASE_URL for project_db)

Users must be seeded into auth_db first (run seed_auth.py before this).
"""

# ruff: noqa: E402  — sys.path must be modified before service imports

import asyncio
import os
import random
import sys
import uuid
from datetime import date, timedelta
from pathlib import Path

PROJECT_SERVICE_DIR = Path(__file__).resolve().parents[2] / "project-service"
AUTH_SERVICE_DIR = Path(__file__).resolve().parents[2] / "auth-service"
sys.path.insert(0, str(PROJECT_SERVICE_DIR))
sys.path.insert(0, str(AUTH_SERVICE_DIR))

from dotenv import load_dotenv

# Prefer explicit env vars set by Docker/seed_all.py; fall back to .env files for local dev.
AUTH_DATABASE_URL = os.environ.get("AUTH_DATABASE_URL", "")
PROJECT_DATABASE_URL = os.environ.get("PROJECT_DATABASE_URL", "")

if not AUTH_DATABASE_URL or not PROJECT_DATABASE_URL:
    load_dotenv(AUTH_SERVICE_DIR / ".env", override=False)
    _auth_db_url = os.environ.get("DATABASE_URL", "")
    load_dotenv(PROJECT_SERVICE_DIR / ".env", override=True)
    _project_db_url = os.environ.get("DATABASE_URL", "")
    if not AUTH_DATABASE_URL:
        AUTH_DATABASE_URL = _auth_db_url
    if not PROJECT_DATABASE_URL:
        PROJECT_DATABASE_URL = _project_db_url

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# ---------------------------------------------------------------------------
# Static data
# ---------------------------------------------------------------------------

PROJECTS = [
    {
        "name": "Backend API",
        "key_prefix": "BE",
        "description": "Core REST API powering the platform — auth, projects, issues.",
    },
    {
        "name": "Frontend App",
        "key_prefix": "FE",
        "description": "React SPA with TypeScript, Tailwind and Vite.",
    },
    {
        "name": "DevOps & Infra",
        "key_prefix": "OPS",
        "description": "CI/CD pipelines, Docker, EC2, RDS, Redis setup.",
    },
    {
        "name": "Mobile App",
        "key_prefix": "MOB",
        "description": "React Native app for iOS and Android.",
    },
    {
        "name": "Data Platform",
        "key_prefix": "DATA",
        "description": "ETL pipelines, analytics dashboards and reporting.",
    },
    {
        "name": "Security & Compliance",
        "key_prefix": "SEC",
        "description": "Penetration testing, OWASP hardening and audits.",
    },
    {
        "name": "API Gateway",
        "key_prefix": "GW",
        "description": "FastAPI reverse proxy — rate limiting, JWT validation, routing.",
    },
    {
        "name": "Developer Experience",
        "key_prefix": "DX",
        "description": "Tooling, linting, seed scripts, Makefile improvements.",
    },
]

ISSUE_TITLES = [
    "Implement JWT refresh token rotation",
    "Add bcrypt password hashing",
    "Create user registration endpoint",
    "Build project CRUD API",
    "Design issue status machine",
    "Add Redis rate limiting middleware",
    "Write Alembic migration for users table",
    "Set up Docker Compose for local dev",
    "Implement MFA TOTP flow",
    "Add full-text search for issues",
    "Fix 307 redirect bug in gateway proxy",
    "Seed database with realistic test data",
    "Configure Nginx reverse proxy",
    "Add pagination to issues list endpoint",
    "Implement issue key generation (atomic SQL)",
    "Write pytest fixtures for auth service",
    "Add CORS middleware to gateway",
    "Create internal user batch endpoint",
    "Build comment thread API",
    "Add issue history audit log",
    "Fix 403 vs 401 auth header response",
    "Implement password reset flow",
    "Add avatar upload endpoint",
    "Set up GitHub Actions CI pipeline",
    "Write integration tests for project service",
    "Add soft-delete to issues",
    "Create project member management API",
    "Implement RBAC role checks",
    "Add issue priority filtering",
    "Configure ALB for EC2 deployment",
    "Migrate from Nginx to ALB",
    "Add Fernet encryption for MFA secrets",
    "Implement JWKS endpoint",
    "Add request ID middleware",
    "Write seed data scripts",
    "Configure pre-commit hooks",
    "Add biome linting for frontend",
    "Build login page in React",
    "Implement axios interceptors for token refresh",
    "Create project dashboard component",
    "Add issue filter sidebar",
    "Build comment component with threading",
    "Set up Tailwind CSS config",
    "Add dark mode support",
    "Write E2E tests with Playwright",
    "Fix stale connection pool issue",
    "Add connection pool tuning to SQLAlchemy",
    "Set up Amazon RDS for production",
    "Configure Redis ElastiCache",
    "Add health check endpoints to all services",
    "Write architecture documentation",
    "Add OpenAPI spec for all endpoints",
    "Implement idempotency keys for issues",
    "Add story points field to issues",
    "Configure log rotation on EC2",
    "Add CloudWatch metrics integration",
    "Write load test with Locust",
    "Fix N+1 query in issues list",
    "Add selectinload to project members query",
    "Implement tag management for issues",
    "Add due date field to issues",
    "Build notification system stub",
    "Create onboarding wizard for new users",
    "Add user profile settings page",
    "Implement timezone support",
    "Write commit message linting rules",
    "Add conventional commits enforcement",
    "Set up branch protection rules",
    "Write PR template",
    "Add code review checklist",
]

ISSUE_DESCRIPTIONS = [
    "This task involves implementing the feature described in the title. Acceptance criteria: unit tests written, ruff/mypy clean, reviewed by a team member.",
    "Research the best approach, implement a solution, and document the decision in context/. At minimum: happy path tests and one error case covered.",
    "Blocked by dependencies in related tickets. Investigate root cause and unblock the team. Update issue status once resolved.",
    "Performance bottleneck identified in profiling. Proposed fix: add index + caching layer. Benchmark before/after to confirm improvement.",
    "Security issue flagged in code review. Immediate fix required. Do not merge until reviewed by security lead.",
    "Bug reported by QA. Steps to reproduce: see attached screenshot. Fix should be backward-compatible and covered by a regression test.",
    "Technical debt item. Low priority but important for maintainability. Allocate time in next sprint if possible.",
    "Feature requested by product team. See PRD for full requirements. Back-end implementation only in this ticket; FE in separate ticket.",
    "Refactor existing code to follow new patterns introduced in this sprint. Ensure no regressions by running the full test suite.",
    "Documentation update needed. Ensure the README, context/ docs, and inline comments reflect the current state of the system.",
]

TAG_NAMES = [
    ("bug", "#DC2626"),
    ("feature", "#2563EB"),
    ("tech-debt", "#D97706"),
    ("security", "#7C3AED"),
    ("performance", "#059669"),
    ("documentation", "#6B7280"),
    ("infra", "#0891B2"),
    ("testing", "#DB2777"),
    ("backend", "#1D4ED8"),
    ("frontend", "#EA580C"),
]

COMMENT_BODIES = [
    "Looks good to me. Just clean up the ruff warnings before merging.",
    "I've reviewed the logic — the edge case on line 42 needs a guard clause.",
    "This is blocked on the auth service migration. Pinging @alice.",
    "PR raised. Please review when you get a chance.",
    "Fixed the N+1 query. Added selectinload() and confirmed with EXPLAIN ANALYZE.",
    "Tests are passing locally. Need CI to confirm before merging.",
    "Found the root cause — stale connection pool. Added pool_pre_ping=True.",
    "Updated the docs to reflect the new response envelope format.",
    "Closed — the issue was already fixed in a previous PR.",
    "Moving to IN_REVIEW. Demo ready for tomorrow's standup.",
    "Added the migration. Running alembic upgrade head now.",
    "LGTM. Approved.",
    "Needs one more review from the security lead before we merge.",
    "Marking as BLOCKED — waiting on infra team to provision RDS.",
]

STATUS_CODES = ["TODO", "IN_PROGRESS", "IN_REVIEW", "BLOCKED", "DONE"]
PRIORITY_CODES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
ROLE_CODES = ["PROJECT_MANAGER", "DEVELOPER", "VIEWER"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _rand_date(days_ahead_min: int = 1, days_ahead_max: int = 60) -> date:
    return date.today() + timedelta(days=random.randint(days_ahead_min, days_ahead_max))


async def _fetch_user_ids(auth_engine) -> list[str]:
    async with auth_engine.connect() as conn:
        result = await conn.execute(
            text(
                "SELECT id FROM users WHERE is_active = true ORDER BY created_at LIMIT 110"
            )
        )
        return [str(row[0]) for row in result.fetchall()]


async def _fetch_lookup_ids(session: AsyncSession) -> dict:
    """Fetch all lookup table IDs keyed by code."""
    statuses = {}
    priorities = {}
    global_roles = {}  # project_roles with project_id IS NULL (global lookup)

    for row in (
        await session.execute(text("SELECT id, code FROM issue_statuses"))
    ).fetchall():
        statuses[row[1]] = str(row[0])

    for row in (
        await session.execute(text("SELECT id, code FROM issue_priorities"))
    ).fetchall():
        priorities[row[1]] = str(row[0])

    for row in (
        await session.execute(
            text("SELECT id, code FROM project_roles WHERE project_id IS NULL")
        )
    ).fetchall():
        global_roles[row[1]] = str(row[0])

    return {
        "statuses": statuses,
        "priorities": priorities,
        "global_roles": global_roles,
    }


# ---------------------------------------------------------------------------
# Seeders
# ---------------------------------------------------------------------------


async def seed(session: AsyncSession, auth_engine) -> None:
    # Already seeded?
    result = await session.execute(text("SELECT COUNT(*) FROM projects"))
    if result.scalar() > 0:
        print("  project_db: projects already seeded — skipping.")
        return

    user_ids = await _fetch_user_ids(auth_engine)
    if not user_ids:
        print("  ERROR: No users found in auth_db. Run seed_auth.py first.")
        return

    lookup = await _fetch_lookup_ids(session)
    statuses = lookup["statuses"]
    priorities = lookup["priorities"]

    if not statuses or not priorities:
        print("  ERROR: Lookup tables empty. Run Alembic migrations first.")
        return

    random.seed(42)  # reproducible data

    print(f"  Seeding {len(PROJECTS)} projects with members, issues, tags, comments...")

    for proj_data in PROJECTS:
        project_id = str(uuid.uuid4())

        # Pick owner from users
        owner_id = random.choice(user_ids)

        # --- Create project ---
        await session.execute(
            text("""
                INSERT INTO projects (id, name, description, key_prefix, issue_seq, owner_id)
                VALUES (:id, :name, :description, :key_prefix, 0, :owner_id)
            """),
            {
                "id": project_id,
                "name": proj_data["name"],
                "description": proj_data["description"],
                "key_prefix": proj_data["key_prefix"],
                "owner_id": owner_id,
            },
        )

        # --- Create project-scoped roles ---
        proj_role_ids: dict[str, str] = {}
        role_definitions = [
            ("PROJECT_MANAGER", "Project Manager", True, True, True),
            ("DEVELOPER", "Developer", True, False, False),
            ("VIEWER", "Viewer", False, False, False),
        ]
        for code, label, can_write, can_delete_i, can_delete_p in role_definitions:
            role_id = str(uuid.uuid4())
            proj_role_ids[code] = role_id
            await session.execute(
                text("""
                    INSERT INTO project_roles
                        (id, code, label, project_id, can_write_issues, can_delete_issues, can_delete_project)
                    VALUES (:id, :code, :label, :project_id, :can_write, :can_delete_i, :can_delete_p)
                """),
                {
                    "id": role_id,
                    "code": code,
                    "label": label,
                    "project_id": project_id,
                    "can_write": can_write,
                    "can_delete_i": can_delete_i,
                    "can_delete_p": can_delete_p,
                },
            )

        # --- Add members (8–15 per project) ---
        member_pool = random.sample(user_ids, min(15, len(user_ids)))
        # Owner is always PROJECT_MANAGER
        await session.execute(
            text("""
                INSERT INTO project_members (id, project_id, user_id, role_id)
                VALUES (:id, :project_id, :user_id, :role_id)
                ON CONFLICT DO NOTHING
            """),
            {
                "id": str(uuid.uuid4()),
                "project_id": project_id,
                "user_id": owner_id,
                "role_id": proj_role_ids["PROJECT_MANAGER"],
            },
        )
        member_ids = [owner_id]
        for i, uid in enumerate(member_pool):
            if uid == owner_id:
                continue
            role = "DEVELOPER" if i % 5 != 0 else "VIEWER"
            await session.execute(
                text("""
                    INSERT INTO project_members (id, project_id, user_id, role_id)
                    VALUES (:id, :project_id, :user_id, :role_id)
                    ON CONFLICT DO NOTHING
                """),
                {
                    "id": str(uuid.uuid4()),
                    "project_id": project_id,
                    "user_id": uid,
                    "role_id": proj_role_ids[role],
                },
            )
            member_ids.append(uid)

        # --- Create tags for this project ---
        tag_ids: list[str] = []
        selected_tags = random.sample(TAG_NAMES, k=random.randint(4, 7))
        for tag_name, tag_color in selected_tags:
            tag_id = str(uuid.uuid4())
            tag_ids.append(tag_id)
            await session.execute(
                text("""
                    INSERT INTO tags (id, name, project_id, color_hex)
                    VALUES (:id, :name, :project_id, :color_hex)
                """),
                {
                    "id": tag_id,
                    "name": tag_name,
                    "project_id": project_id,
                    "color_hex": tag_color,
                },
            )

        # --- Create issues (15–25 per project) ---
        num_issues = random.randint(15, 25)
        available_titles = random.sample(
            ISSUE_TITLES, min(num_issues, len(ISSUE_TITLES))
        )

        for seq, title in enumerate(available_titles, start=1):
            issue_id = str(uuid.uuid4())
            issue_key = f"{proj_data['key_prefix']}-{seq}"
            status_code = random.choices(
                STATUS_CODES, weights=[20, 30, 15, 10, 25], k=1
            )[0]
            priority_code = random.choices(
                PRIORITY_CODES, weights=[5, 20, 45, 30], k=1
            )[0]
            assignee_id = random.choice(member_ids) if random.random() > 0.2 else None
            reporter_id = random.choice(member_ids)
            has_due = random.random() > 0.4
            story_pts = random.choice([1, 2, 3, 5, 8, 13, None, None])

            await session.execute(
                text("""
                    UPDATE projects SET issue_seq = :seq WHERE id = :pid
                """),
                {"seq": seq, "pid": project_id},
            )

            await session.execute(
                text("""
                    INSERT INTO issues (
                        id, project_id, issue_key, title, description,
                        status_id, priority_id, assignee_id, reporter_id,
                        due_date, story_points
                    ) VALUES (
                        :id, :project_id, :issue_key, :title, :description,
                        :status_id, :priority_id, :assignee_id, :reporter_id,
                        :due_date, :story_points
                    )
                """),
                {
                    "id": issue_id,
                    "project_id": project_id,
                    "issue_key": issue_key,
                    "title": title,
                    "description": random.choice(ISSUE_DESCRIPTIONS),
                    "status_id": statuses[status_code],
                    "priority_id": priorities[priority_code],
                    "assignee_id": assignee_id,
                    "reporter_id": reporter_id,
                    "due_date": _rand_date() if has_due else None,
                    "story_points": story_pts,
                },
            )

            # Attach 0–3 tags per issue
            if tag_ids:
                num_tags = random.randint(0, min(3, len(tag_ids)))
                for tag_id in random.sample(tag_ids, num_tags):
                    await session.execute(
                        text("""
                            INSERT INTO issue_tags (issue_id, tag_id)
                            VALUES (:issue_id, :tag_id)
                            ON CONFLICT DO NOTHING
                        """),
                        {"issue_id": issue_id, "tag_id": tag_id},
                    )

            # Add 1–4 comments per issue
            num_comments = random.randint(1, 4)
            for _ in range(num_comments):
                await session.execute(
                    text("""
                        INSERT INTO comments (id, issue_id, author_id, content)
                        VALUES (:id, :issue_id, :author_id, :content)
                    """),
                    {
                        "id": str(uuid.uuid4()),
                        "issue_id": issue_id,
                        "author_id": random.choice(member_ids),
                        "content": random.choice(COMMENT_BODIES),
                    },
                )

    await session.commit()
    print(
        f"  ✔  {len(PROJECTS)} projects seeded with members, issues, tags, and comments."
    )


async def main() -> None:
    auth_engine = create_async_engine(AUTH_DATABASE_URL, echo=False)
    proj_engine = create_async_engine(PROJECT_DATABASE_URL, echo=False)
    factory = async_sessionmaker(
        proj_engine, class_=AsyncSession, expire_on_commit=False
    )

    async with factory() as session:
        await seed(session, auth_engine)

    await auth_engine.dispose()
    await proj_engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
