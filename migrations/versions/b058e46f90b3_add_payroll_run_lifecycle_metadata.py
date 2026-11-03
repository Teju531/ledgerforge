
"""add payroll run lifecycle metadata

Revision ID: b058e46f90b3
Revises: df4f0098ae9e
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b058e46f90b3"
down_revision: Union[str, Sequence[str], None] = "df4f0098ae9e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add payroll lifecycle metadata."""

    # Add nullable columns to preserve existing historical records.
    op.add_column(
        "payroll_runs",
        sa.Column("run_by", sa.String(100), nullable=True),
    )
    op.add_column(
        "payroll_runs",
        sa.Column("pay_date", sa.Date(), nullable=True),
    )
    op.add_column(
        "payroll_runs",
        sa.Column("paid_at", sa.DateTime(), nullable=True),
    )
    op.add_column(
        "payroll_runs",
        sa.Column("employees_paid", sa.Integer(), nullable=True),
    )
    op.add_column(
        "payroll_runs",
        sa.Column("total_gross", sa.Numeric(12, 2), nullable=True),
    )
    op.add_column(
        "payroll_runs",
        sa.Column("total_deductions", sa.Numeric(12, 2), nullable=True),
    )
    op.add_column(
        "payroll_runs",
        sa.Column("total_net", sa.Numeric(12, 2), nullable=True),
    )
    op.add_column(
        "payroll_runs",
        sa.Column("idempotency_key", sa.String(100), nullable=True),
    )
    op.add_column(
        "payroll_runs",
        sa.Column("journal_entry_id", sa.String(30), nullable=True),
    )
    op.add_column(
        "payroll_runs",
        sa.Column("approved_by", sa.String(100), nullable=True),
    )
    op.add_column(
        "payroll_runs",
        sa.Column("approved_at", sa.DateTime(), nullable=True),
    )
    op.add_column(
        "payroll_runs",
        sa.Column("processed_at", sa.DateTime(), nullable=True),
    )
    op.add_column(
        "payroll_runs",
        sa.Column("calculation_version", sa.String(50), nullable=True),
    )

    # Prevent duplicate payroll processing and journal references.
    op.create_unique_constraint(
        "uq_payroll_runs_idempotency_key",
        "payroll_runs",
        ["idempotency_key"],
    )

    op.create_unique_constraint(
        "uq_payroll_runs_journal_entry_id",
        "payroll_runs",
        ["journal_entry_id"],
    )

    # Link payroll runs to their posted journal entries.
    op.create_foreign_key(
        "fk_payroll_runs_journal_entry",
        "payroll_runs",
        "journal_entries",
        ["journal_entry_id"],
        ["entry_id"],
    )


def downgrade() -> None:
    """Remove payroll lifecycle metadata."""

    op.drop_constraint(
        "fk_payroll_runs_journal_entry",
        "payroll_runs",
        type_="foreignkey",
    )

    op.drop_constraint(
        "uq_payroll_runs_journal_entry_id",
        "payroll_runs",
        type_="unique",
    )

    op.drop_constraint(
        "uq_payroll_runs_idempotency_key",
        "payroll_runs",
        type_="unique",
    )

    op.drop_column("payroll_runs", "calculation_version")
    op.drop_column("payroll_runs", "processed_at")
    op.drop_column("payroll_runs", "approved_at")
    op.drop_column("payroll_runs", "approved_by")
    op.drop_column("payroll_runs", "journal_entry_id")
    op.drop_column("payroll_runs", "idempotency_key")
    op.drop_column("payroll_runs", "total_net")
    op.drop_column("payroll_runs", "total_deductions")
    op.drop_column("payroll_runs", "total_gross")
    op.drop_column("payroll_runs", "employees_paid")
    op.drop_column("payroll_runs", "paid_at")
    op.drop_column("payroll_runs", "pay_date")
    op.drop_column("payroll_runs", "run_by")
