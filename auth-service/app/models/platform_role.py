"""ORM model for the platform_roles lookup table."""

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PlatformRole(Base):
    """Lookup table for platform-level roles (ADMIN, USER).

    Seeded via Alembic migration — never modified at runtime.
    Role codes are referenced by the User model as a FK constraint.
    """

    __tablename__ = "platform_roles"

    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
