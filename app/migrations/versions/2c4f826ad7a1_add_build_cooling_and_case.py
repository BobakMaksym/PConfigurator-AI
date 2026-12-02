"""Add case and cooling slots to builds."""

from alembic import op
import sqlalchemy as sa

revision = "2c4f826ad7a1"
down_revision = "2fce4c5f8102"
branch_labels = None
depends_on = None

COMPONENT_TABLES = (
    ("case", "Cases"),
    ("cpu_cooler", "CpuCoolers"),
    ("case_fan", "CaseFans"),
)


def upgrade() -> None:
    for column, component_table in COMPONENT_TABLES:
        op.add_column("builds", sa.Column(column, sa.Integer(), nullable=True))
        op.create_index(f"ix_builds_{column}", "builds", [column])
        op.create_foreign_key(
            f"fk_builds_{column}",
            "builds",
            component_table,
            [column],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    for column, _ in reversed(COMPONENT_TABLES):
        op.drop_constraint(f"fk_builds_{column}", "builds", type_="foreignkey")
        op.drop_index(f"ix_builds_{column}", table_name="builds")
        op.drop_column("builds", column)
