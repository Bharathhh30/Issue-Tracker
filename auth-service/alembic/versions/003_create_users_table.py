"""create users table

Revision ID: 003
Revises: 002
Create Date: 2026-04-28

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID

revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column(
            "id",
            UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("email", sa.VARCHAR(255), unique=True, nullable=False),
        sa.Column("password_hash", sa.VARCHAR(255), nullable=True),
        sa.Column("username", sa.VARCHAR(100), unique=True, nullable=False),
        sa.Column("display_name", sa.VARCHAR(255), nullable=True),
        sa.Column("avatar_url", sa.TEXT(), nullable=True),
        sa.Column("bio", sa.TEXT(), nullable=True),
        sa.Column(
            "timezone",
            sa.VARCHAR(64),
            nullable=False,
            server_default=sa.text("'UTC'"),
        ),
        sa.Column(
            "is_active",
            sa.BOOLEAN(),
            nullable=False,
            server_default=sa.text("TRUE"),
        ),
        sa.Column(
            "role_code",
            sa.VARCHAR(20),
            sa.ForeignKey("platform_roles.code", onupdate="CASCADE"),
            nullable=False,
            server_default=sa.text("'USER'"),
        ),
        sa.Column(
            "mfa_enabled",
            sa.BOOLEAN(),
            nullable=False,
            server_default=sa.text("FALSE"),
        ),
        sa.Column("mfa_secret", sa.VARCHAR(64), nullable=True),
        sa.Column(
            "created_at",
            TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column(
            "updated_at",
            TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )

    op.create_index("idx_users_email", "users", ["email"], unique=True)
    op.create_index("idx_users_username", "users", ["username"], unique=True)
    op.create_index("idx_users_role_code", "users", ["role_code"], unique=False)


def downgrade() -> None:
    op.drop_index("idx_users_role_code", table_name="users")
    op.drop_index("idx_users_username", table_name="users")
    op.drop_index("idx_users_email", table_name="users")
    op.drop_table("users")
