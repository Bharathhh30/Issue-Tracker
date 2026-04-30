"""ORM model for the users table."""

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from sqlalchemy.types import TIMESTAMP

from app.db.base import Base


class User(Base):
    """Represents an authenticated user account in auth_db.

    password_hash is nullable to support future OAuth-only accounts that
    have no local password. All Sprint 1 registrations will always set it.

    updated_at is managed by both the DB trigger (migration 005) and the
    ORM-level onupdate as a safety net for in-process updates that bypass
    the trigger.
    """

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    # nullable=True — OAuth users in Sprint 2 will have no local password
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    username: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    role_code: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("platform_roles.code"),
        nullable=False,
        default="USER",
    )
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # mfa_secret stored only when MFA is enabled — VARCHAR(255) to hold Fernet-encrypted value
    mfa_secret: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),  # ORM-level safety net alongside DB trigger in migration 005
    )
