"""SQLAlchemy declarative base shared by all ORM models in auth-service."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all auth-service ORM models.

    All models must inherit from this class so Alembic autogenerate
    can detect schema changes across the full auth_db surface.
    """
