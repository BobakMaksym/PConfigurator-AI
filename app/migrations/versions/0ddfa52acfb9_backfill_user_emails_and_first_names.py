"""backfill user emails and first names

Revision ID: 0ddfa52acfb9
Revises: 98fd6135f9e1
Create Date: 2026-11-20 21:53:48.629855

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0ddfa52acfb9"
down_revision: Union[str, Sequence[str], None] = "98fd6135f9e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(sa.text("""
        UPDATE users
        SET email = COALESCE(email, username || '@gmail.com'),
            first_name = COALESCE(first_name, username)
        WHERE username IS NOT NULL
          AND (email IS NULL OR first_name IS NULL)
    """))


def downgrade() -> None:
    """Preserve populated profile data on downgrade."""
    pass
