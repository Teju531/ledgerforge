
"""add payroll parameters table

Revision ID: 49cc908de149
Revises: a09b9b291287
Create Date: 2026-11-05 11:51:52.237558
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "49cc908de149"
down_revision: Union[str, Sequence[str], None] = "a09b9b291287"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the payroll_parameters table."""

    op.create_table(
        "payroll_parameters",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("financial_year", sa.String(length=9), nullable=False),
        sa.Column("parameter_name", sa.String(length=100), nullable=False),
        sa.Column("parameter_value", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        op.f("ix_payroll_parameters_financial_year"),
        "payroll_parameters",
        ["financial_year"],
        unique=False,
    )

    op.create_index(
        op.f("ix_payroll_parameters_id"),
        "payroll_parameters",
        ["id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove the payroll_parameters table."""

    op.drop_index(
        op.f("ix_payroll_parameters_id"),
        table_name="payroll_parameters",
    )

    op.drop_index(
        op.f("ix_payroll_parameters_financial_year"),
        table_name="payroll_parameters",
    )

    op.drop_table("payroll_parameters")
