"""increase mfa_secret column length to 255

Revision ID: 006
Revises: 005
Create Date: 2026-04-30

Fernet-encrypted TOTP secrets are ~120 characters — VARCHAR(64) is too small.
Widening to VARCHAR(255) to accommodate the ciphertext.
"""

import sqlalchemy as sa
from alembic import op

revision = "006"
down_revision = "005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "users",
        "mfa_secret",
        existing_type=sa.String(64),
        type_=sa.String(255),
        existing_nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "users",
        "mfa_secret",
        existing_type=sa.String(255),
        type_=sa.String(64),
        existing_nullable=True,
    )
