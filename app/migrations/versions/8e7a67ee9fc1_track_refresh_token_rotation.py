"""Track refresh token rotation.

Revision ID: 8e7a67ee9fc1
Revises: 761a69ec737f
"""

import sqlalchemy as sa
from alembic import op

revision = "8e7a67ee9fc1"
down_revision = "761a69ec737f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("email_verified", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    # The earlier migration generated these addresses without verifying them.
    op.execute(
        "UPDATE users SET email_verified = true "
        "WHERE active AND lower(email) <> lower(username || '@gmail.com')"
    )
    op.add_column(
        "refresh_tokens",
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.add_column("refresh_tokens", sa.Column("used_at", sa.DateTime(timezone=True)))
    op.create_index(
        "uq_refresh_tokens_active_session",
        "refresh_tokens",
        ["session_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )


def downgrade() -> None:
    op.drop_index("uq_refresh_tokens_active_session", table_name="refresh_tokens")
    op.drop_column("refresh_tokens", "used_at")
    op.drop_column("refresh_tokens", "created_at")
    op.drop_column("users", "email_verified")
