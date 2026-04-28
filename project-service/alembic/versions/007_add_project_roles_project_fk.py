"""add project_roles project_id foreign key

Revision ID: 007
Revises: 006
Create Date: 2025-04-29
"""

from typing import Sequence, Union

from alembic import op

revision: str = "007"
down_revision: Union[str, None] = "006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_foreign_key(
        "fk_project_roles_project_id",
        "project_roles",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_project_roles_project_id",
        "project_roles",
        type_="foreignkey",
    )
