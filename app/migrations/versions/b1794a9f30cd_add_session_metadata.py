"""Add session metadata.

Revision ID: b1794a9f30cd
Revises: 8e7a67ee9fc1
"""

import sqlalchemy as sa
from alembic import op

revision = "b1794a9f30cd"
down_revision = "8e7a67ee9fc1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("sessions", sa.Column("device_name", sa.String(), nullable=True))
    op.add_column("sessions", sa.Column("client_name", sa.String(), nullable=True))
    op.add_column("sessions", sa.Column("location", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("sessions", "location")
    op.drop_column("sessions", "client_name")
    op.drop_column("sessions", "device_name")
