"""add employer payroll totals and contributions

Revision ID: b42f71d8c903
Revises: c51137b0bc46
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b42f71d8c903"
down_revision: Union[str, Sequence[str], None] = "c51137b0bc46"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "payroll_runs",
        sa.Column(
            "total_employer_contributions",
            sa.Numeric(12, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
    op.add_column(
        "payroll_runs",
        sa.Column(
            "total_employer_cost",
            sa.Numeric(12, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
    op.add_column(
        "payroll_items",
        sa.Column(
            "pf_employer",
            sa.Numeric(12, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
    op.add_column(
        "payroll_items",
        sa.Column(
            "esi_employer",
            sa.Numeric(12, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
    op.add_column(
        "payroll_items",
        sa.Column(
            "employer_cost",
            sa.Numeric(12, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )


def downgrade() -> None:
    op.drop_column("payroll_items", "employer_cost")
    op.drop_column("payroll_items", "esi_employer")
    op.drop_column("payroll_items", "pf_employer")
    op.drop_column("payroll_runs", "total_employer_cost")
    op.drop_column("payroll_runs", "total_employer_contributions")
