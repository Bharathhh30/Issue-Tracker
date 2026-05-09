"""create issues, issue_tags, and issue_history tables

Revision ID: 009
Revises: 008
Create Date: 2026-05-01
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "009"
down_revision: str | None = "008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "issues",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "project_id",
            sa.Uuid(),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("issue_key", sa.String(50), nullable=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "status_id",
            sa.Uuid(),
            sa.ForeignKey("issue_statuses.id"),
            nullable=False,
        ),
        sa.Column(
            "priority_id",
            sa.Uuid(),
            sa.ForeignKey("issue_priorities.id"),
            nullable=False,
        ),
        sa.Column("assignee_id", sa.Uuid(), nullable=True),
        sa.Column("reporter_id", sa.Uuid(), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("story_points", sa.SmallInteger(), nullable=True),
        sa.Column(
            "is_deleted",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("project_id", "issue_key", name="uq_issues_project_key"),
    )

    op.create_index("ix_issues_project_id", "issues", ["project_id"])
    op.create_index("ix_issues_status_id", "issues", ["status_id"])
    op.create_index("ix_issues_priority_id", "issues", ["priority_id"])
    op.create_index("ix_issues_assignee_id", "issues", ["assignee_id"])
    op.create_index("ix_issues_reporter_id", "issues", ["reporter_id"])
    op.create_index("ix_issues_is_deleted", "issues", ["is_deleted"])

    # ── tags (project-scoped tag master table) ────────────────────────
    op.create_table(
        "tags",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column(
            "project_id",
            sa.Uuid(),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "color_hex",
            sa.String(7),
            nullable=False,
            server_default="#6B7280",
        ),
        sa.UniqueConstraint("project_id", "name", name="uq_tags_project_name"),
    )

    op.create_index("ix_tags_project_id", "tags", ["project_id"])

    # ── issue_tags (junction) ─────────────────────────────────────────────
    op.create_table(
        "issue_tags",
        sa.Column(
            "issue_id",
            sa.Uuid(),
            sa.ForeignKey("issues.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "tag_id",
            sa.Uuid(),
            sa.ForeignKey("tags.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("issue_id", "tag_id", name="pk_issue_tags"),
    )

    # ── issue_history ─────────────────────────────────────────────────────
    op.create_table(
        "issue_history",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "issue_id",
            sa.Uuid(),
            sa.ForeignKey("issues.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("changed_by", sa.Uuid(), nullable=False),
        sa.Column("changed_by_username", sa.String(100), nullable=False),
        sa.Column(
            "field_name",
            sa.String(50),
            sa.ForeignKey("issue_history_fields.code"),
            nullable=False,
        ),
        sa.Column("old_value", sa.Text(), nullable=True),
        sa.Column("new_value", sa.Text(), nullable=True),
        sa.Column(
            "changed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    op.create_index("ix_issue_history_issue_id", "issue_history", ["issue_id"])
    op.create_index("ix_issue_history_changed_by", "issue_history", ["changed_by"])


def downgrade() -> None:
    op.drop_index("ix_issue_history_changed_by")
    op.drop_index("ix_issue_history_issue_id")
    op.drop_table("issue_history")
    op.drop_table("issue_tags")
    op.drop_index("ix_tags_project_id")
    op.drop_table("tags")
    op.drop_index("ix_issues_is_deleted")
    op.drop_index("ix_issues_reporter_id")
    op.drop_index("ix_issues_assignee_id")
    op.drop_index("ix_issues_priority_id")
    op.drop_index("ix_issues_status_id")
    op.drop_index("ix_issues_project_id")
    op.drop_table("issues")
