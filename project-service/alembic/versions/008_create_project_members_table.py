"""create project_members table

Revision ID: 008
Revises: 007
Create Date: 2025-04-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "project_members",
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
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "role_id",
            sa.Uuid(),
            sa.ForeignKey("project_roles.id"),
            nullable=False,
        ),
        sa.Column(
            "joined_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("project_id", "user_id", name="uq_pm_project_user"),
    )

    op.create_index("idx_pm_project_id", "project_members", ["project_id"])
    op.create_index("idx_pm_user_id", "project_members", ["user_id"])


def downgrade() -> None:
    op.drop_index("idx_pm_user_id", table_name="project_members")
    op.drop_index("idx_pm_project_id", table_name="project_members")
    op.drop_table("project_members")
