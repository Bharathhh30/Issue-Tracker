"""Seed auth_db with 100+ users.

Run from repo root:
    python scripts/seed_data/seed_auth.py

Requires auth-service/.env to be present (DATABASE_URL for auth_db).
Password for all seeded users: Admin@12345678
"""

# ruff: noqa: E402  — sys.path must be modified before service imports
import asyncio
import os
import sys
import uuid
from pathlib import Path

# Allow importing from auth-service
AUTH_SERVICE_DIR = Path(__file__).resolve().parents[2] / "auth-service"
sys.path.insert(0, str(AUTH_SERVICE_DIR))

import bcrypt
from dotenv import load_dotenv

load_dotenv(AUTH_SERVICE_DIR / ".env")

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

DATABASE_URL = os.environ["DATABASE_URL"]
SEED_PASSWORD = "Admin@12345678"

# ---------------------------------------------------------------------------
# User data — 100 realistic users across different roles
# ---------------------------------------------------------------------------

FIRST_NAMES = [
    "Alice",
    "Bob",
    "Charlie",
    "Diana",
    "Ethan",
    "Fiona",
    "George",
    "Hannah",
    "Ivan",
    "Julia",
    "Kevin",
    "Laura",
    "Michael",
    "Nina",
    "Oscar",
    "Priya",
    "Quinn",
    "Rachel",
    "Samuel",
    "Tanya",
    "Uma",
    "Victor",
    "Wendy",
    "Xavier",
    "Yara",
    "Zach",
    "Aaron",
    "Beth",
    "Carlos",
    "Dina",
    "Erik",
    "Fatima",
    "Glen",
    "Hina",
    "Igor",
    "Jasmine",
    "Kai",
    "Lena",
    "Marco",
    "Nadia",
    "Omar",
    "Pam",
    "Raj",
    "Sara",
    "Tom",
    "Ursula",
    "Vince",
    "Willa",
    "Xena",
    "Yusuf",
    "Zara",
    "Andre",
    "Bella",
    "Cyrus",
    "Dana",
    "Eliot",
    "Freya",
    "Gavin",
    "Holly",
    "Ilan",
    "Jess",
    "Kirk",
    "Luna",
    "Milo",
    "Nova",
    "Odin",
    "Petra",
    "Quill",
    "Remy",
    "Sasha",
    "Theo",
    "Una",
    "Vera",
    "Wade",
    "Xin",
    "Yolanda",
    "Zeus",
    "Amira",
    "Bram",
    "Cleo",
    "Drew",
    "Eve",
    "Felix",
    "Grace",
    "Hugo",
    "Iris",
    "Jake",
    "Kira",
    "Leo",
    "Maya",
    "Noel",
    "Olive",
    "Penn",
    "Rosa",
    "Seth",
    "Tara",
    "Ugo",
    "Vila",
    "Wren",
    "Xyla",
    "Yael",
    "Zion",
]

LAST_NAMES = [
    "Smith",
    "Johnson",
    "Williams",
    "Brown",
    "Jones",
    "Garcia",
    "Miller",
    "Davis",
    "Wilson",
    "Moore",
    "Taylor",
    "Anderson",
    "Thomas",
    "Jackson",
    "White",
    "Harris",
    "Martin",
    "Thompson",
    "Young",
    "Allen",
    "King",
    "Wright",
    "Scott",
    "Torres",
    "Nguyen",
    "Hill",
    "Flores",
    "Green",
    "Adams",
    "Nelson",
    "Baker",
    "Hall",
    "Rivera",
    "Campbell",
    "Mitchell",
    "Carter",
    "Roberts",
    "Gomez",
    "Phillips",
    "Evans",
    "Turner",
    "Diaz",
    "Parker",
    "Cruz",
    "Edwards",
    "Collins",
    "Reyes",
    "Stewart",
    "Morris",
    "Sanchez",
    "Reed",
    "Foster",
    "Ward",
    "Cox",
    "Howard",
    "Ramirez",
    "Barnes",
    "Bell",
    "Henderson",
    "Coleman",
    "Jenkins",
    "Perry",
    "Powell",
    "Long",
    "Patterson",
    "Hughes",
    "Flores",
    "Washington",
    "Butler",
    "Simmons",
    "Griffin",
    "Foster",
    "Grant",
    "Patel",
    "Shah",
    "Kumar",
    "Singh",
    "Chen",
    "Wang",
    "Zhang",
    "Lee",
    "Kim",
    "Park",
    "Choi",
    "Yamamoto",
    "Tanaka",
    "Sato",
    "Suzuki",
    "Muller",
    "Schmidt",
    "Klein",
    "Weber",
    "Becker",
    "Hoffman",
    "Fischer",
    "Meyer",
    "Wagner",
    "Bauer",
    "Koch",
]

TIMEZONES = [
    "UTC",
    "America/New_York",
    "America/Chicago",
    "America/Los_Angeles",
    "America/Denver",
    "Europe/London",
    "Europe/Paris",
    "Europe/Berlin",
    "Asia/Kolkata",
    "Asia/Tokyo",
    "Asia/Singapore",
    "Australia/Sydney",
]

BIOS = [
    "Full-stack developer passionate about clean code.",
    "Backend engineer with a love for distributed systems.",
    "Frontend specialist who obsesses over UX.",
    "DevOps engineer keeping services alive 24/7.",
    "QA lead who finds bugs before users do.",
    "Product manager bridging tech and business.",
    "Data engineer building pipelines at scale.",
    "Security engineer protecting everything.",
    "Mobile developer for iOS and Android.",
    "Machine learning engineer exploring AI.",
    "Open source contributor in spare time.",
    "Loves pair programming and TDD.",
    "Remote worker from three continents.",
    "Coffee-driven code slinger.",
    "Turning requirements into shipping features.",
]


def _hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt(rounds=12)).decode()


def _build_users() -> list[dict]:
    users = []
    password_hash = _hash_password(SEED_PASSWORD)
    used_usernames: set[str] = set()
    used_emails: set[str] = set()

    # First user is always the admin
    users.append(
        {
            "id": str(uuid.uuid4()),
            "email": "admin@issuetracker.dev",
            "password_hash": password_hash,
            "username": "admin",
            "display_name": "System Admin",
            "bio": "Platform administrator.",
            "timezone": "UTC",
            "is_active": True,
            "role_code": "ADMIN",
            "mfa_enabled": False,
        }
    )
    used_usernames.add("admin")
    used_emails.add("admin@issuetracker.dev")

    idx = 0
    while len(users) < 102:  # 1 admin + 101 regular users
        first = FIRST_NAMES[idx % len(FIRST_NAMES)]
        last = LAST_NAMES[idx % len(LAST_NAMES)]
        base_username = f"{first.lower()}.{last.lower()}"
        username = base_username
        counter = 1
        while username in used_usernames:
            username = f"{base_username}{counter}"
            counter += 1

        email = f"{username}@issuetracker.dev"
        while email in used_emails:
            email = f"{username}{counter}@issuetracker.dev"
            counter += 1

        used_usernames.add(username)
        used_emails.add(email)

        users.append(
            {
                "id": str(uuid.uuid4()),
                "email": email,
                "password_hash": password_hash,
                "username": username,
                "display_name": f"{first} {last}",
                "bio": BIOS[idx % len(BIOS)],
                "timezone": TIMEZONES[idx % len(TIMEZONES)],
                "is_active": True,
                "role_code": "USER",
                "mfa_enabled": False,
            }
        )
        idx += 1

    return users


async def seed(session: AsyncSession) -> None:
    # Check if already seeded
    result = await session.execute(
        text("SELECT COUNT(*) FROM users WHERE email = 'admin@issuetracker.dev'")
    )
    if result.scalar() > 0:
        print("  auth_db: users already seeded — skipping.")
        return

    users = _build_users()
    print(f"  Seeding {len(users)} users into auth_db...")

    for u in users:
        await session.execute(
            text("""
                INSERT INTO users (id, email, password_hash, username, display_name,
                                   bio, timezone, is_active, role_code, mfa_enabled)
                VALUES (:id, :email, :password_hash, :username, :display_name,
                        :bio, :timezone, :is_active, :role_code, :mfa_enabled)
                ON CONFLICT (email) DO NOTHING
            """),
            u,
        )

    await session.commit()
    print(f"  ✔  {len(users)} users seeded (password: {SEED_PASSWORD})")


async def main() -> None:
    engine = create_async_engine(DATABASE_URL, echo=False)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        await seed(session)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
