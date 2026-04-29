"""create platform_roles table

Revision ID: 001
Revises: None
Create Date: 2026-04-28

"""

import sqlalchemy as sa
from alembic import op

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "platform_roles",
        sa.Column("code", sa.VARCHAR(20), primary_key=True, nullable=False),
        sa.Column("label", sa.VARCHAR(100), nullable=False),
        sa.Column("description", sa.TEXT(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("platform_roles")
