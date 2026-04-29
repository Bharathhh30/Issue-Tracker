"""create projects table

Revision ID: 006
Revises: 005
Create Date: 2025-04-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("key_prefix", sa.String(10), nullable=False, unique=True),
        sa.Column(
            "issue_seq",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column(
            "is_archived",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "key_prefix ~ '^[A-Z]{2,10}$'",
            name="chk_projects_key_prefix",
        ),
    )

    op.create_index("idx_projects_owner_id", "projects", ["owner_id"])
    op.create_index("idx_projects_key_prefix", "projects", ["key_prefix"])


def downgrade() -> None:
    op.drop_index("idx_projects_key_prefix", table_name="projects")
    op.drop_index("idx_projects_owner_id", table_name="projects")
    op.drop_table("projects")
