
"""create payroll runs and items tables

Revision ID: 9fefb99c0b05
Revises: d66bcf7d941c
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9fefb99c0b05"
down_revision: Union[str, Sequence[str], None] = "d66bcf7d941c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "payroll_runs",
        sa.Column("run_id", sa.String(30), primary_key=True),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column(
            "status",
            sa.String(20),
            nullable=False,
            server_default="completed",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_table(
        "payroll_items",
        sa.Column(
            "payroll_item_id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("run_id", sa.String(30), nullable=False),
        sa.Column("employee_id", sa.String(10), nullable=False),
        sa.Column("earned_fixed_pay", sa.Numeric(12, 2), nullable=False),
        sa.Column("overtime_pay", sa.Numeric(12, 2), nullable=False),
        sa.Column("variable_pay", sa.Numeric(12, 2), nullable=False),
        sa.Column("gross_pay", sa.Numeric(12, 2), nullable=False),
        sa.Column("pf_employee", sa.Numeric(12, 2), nullable=False),
        sa.Column("esi_employee", sa.Numeric(12, 2), nullable=False),
        sa.Column("professional_tax", sa.Numeric(12, 2), nullable=False),
        sa.Column("tds", sa.Numeric(12, 2), nullable=False),
        sa.Column("other_deductions", sa.Numeric(12, 2), nullable=False),
        sa.Column("total_deductions", sa.Numeric(12, 2), nullable=False),
        sa.Column("net_pay", sa.Numeric(12, 2), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["payroll_runs.run_id"]),
        sa.ForeignKeyConstraint(["employee_id"], ["employees.employee_id"]),
        sa.UniqueConstraint(
            "run_id",
            "employee_id",
            name="uq_payroll_items_run_employee",
        ),
    )


def downgrade() -> None:
    op.drop_table("payroll_items")
    op.drop_table("payroll_runs")
