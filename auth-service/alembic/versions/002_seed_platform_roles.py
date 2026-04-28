"""seed platform_roles

Revision ID: 002
Revises: 001
Create Date: 2026-04-28

"""

import sqlalchemy as sa
from alembic import op

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None

platform_roles_table = sa.table(
    "platform_roles",
    sa.column("code", sa.VARCHAR(20)),
    sa.column("label", sa.VARCHAR(100)),
    sa.column("description", sa.TEXT()),
)


def upgrade() -> None:
    op.bulk_insert(
        platform_roles_table,
        [
            {
                "code": "ADMIN",
                "label": "Administrator",
                "description": "Full platform access. Can manage all users and projects.",
            },
            {
                "code": "USER",
                "label": "User",
                "description": "Standard user. Project access controlled by project_roles.",
            },
        ],
    )


def downgrade() -> None:
    op.execute(
        sa.delete(platform_roles_table).where(
            platform_roles_table.c.code.in_(["ADMIN", "USER"])
        )
    )
