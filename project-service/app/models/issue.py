import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    Text,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class IssueStatus(Base):
    __tablename__ = "issue_statuses"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_terminal: Mapped[bool] = mapped_column(
        server_default=text("false"), nullable=False
    )
    sort_order: Mapped[int] = mapped_column(server_default=text("0"), nullable=False)


class IssuePriority(Base):
    __tablename__ = "issue_priorities"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(server_default=text("0"), nullable=False)
    color_hex: Mapped[str] = mapped_column(
        String(7), server_default=text("'#6B7280'"), nullable=False
    )


class IssueHistoryField(Base):
    __tablename__ = "issue_history_fields"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    value_type: Mapped[str] = mapped_column(String(20), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class Issue(Base):
    __tablename__ = "issues"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    issue_key: Mapped[str | None] = mapped_column(String(50), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("issue_statuses.id"),
        nullable=False,
    )
    priority_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("issue_priorities.id"),
        nullable=False,
    )
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    reporter_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    story_points: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    is_deleted: Mapped[bool] = mapped_column(
        Boolean, server_default=text("false"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
        nullable=False,
    )

    # Relationships
    project: Mapped["Project"] = relationship(back_populates="issues")
    status: Mapped["IssueStatus"] = relationship(foreign_keys=[status_id])
    priority: Mapped["IssuePriority"] = relationship(foreign_keys=[priority_id])
    tags: Mapped[list["IssueTag"]] = relationship(
        back_populates="issue", cascade="all, delete-orphan"
    )
    history: Mapped[list["IssueHistory"]] = relationship(
        back_populates="issue", cascade="all, delete-orphan"
    )


class Tag(Base):
    """Project-scoped tag master table. Created on the fly."""

    __tablename__ = "tags"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    color_hex: Mapped[str] = mapped_column(
        String(7), server_default=text("'#6B7280'"), nullable=False
    )

    # Relationships
    issue_tags: Mapped[list["IssueTag"]] = relationship(back_populates="tag")


class IssueTag(Base):
    """Junction table linking issues to tags."""

    __tablename__ = "issue_tags"

    issue_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("issues.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tag_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
    )

    # Relationships
    issue: Mapped["Issue"] = relationship(back_populates="tags")
    tag: Mapped["Tag"] = relationship(back_populates="issue_tags")


class IssueHistory(Base):
    __tablename__ = "issue_history"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    issue_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("issues.id", ondelete="CASCADE"),
        nullable=False,
    )
    changed_by: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    changed_by_username: Mapped[str] = mapped_column(String(100), nullable=False)
    field_name: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("issue_history_fields.code"),
        nullable=False,
    )
    old_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
        nullable=False,
    )

    issue: Mapped["Issue"] = relationship(back_populates="history")


# Avoid circular import — use TYPE_CHECKING for forward ref
from app.models.project import Project  # noqa: E402

Project.issues = relationship(
    "Issue", back_populates="project", cascade="all, delete-orphan"
)
