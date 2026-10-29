from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class PayrollRun(Base):
    """Database model tracking a monthly payroll processing batch.

    Each record represents one payroll cycle (for example, March 2026 payroll).
    """

    __tablename__ = "payroll_runs"

    # Unique identifier for the payroll batch (e.g., 'PR_2026_03')
    run_id: Mapped[str] = mapped_column(
        String(30), primary_key=True
    )
    # Start date of the pay cycle (e.g., 2026-03-01)
    period_start: Mapped[date] = mapped_column(
        Date, nullable=False
    )
    # End date of the pay cycle (e.g., 2026-03-31)
    period_end: Mapped[date] = mapped_column(
        Date, nullable=False
    )
    # Execution status of this payroll run (e.g., 'draft', 'processing', 'completed')
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="completed"
    )
    # Timestamp recording when this batch was executed
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )
    total_employer_contributions: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        server_default=text("0"),
    )
    total_employer_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        server_default=text("0"),
    )


class PayrollItem(Base):
    """Database model storing the individual monthly payslip breakdown for each employee."""

    __tablename__ = "payroll_items"

    # Auto-incrementing unique ID for each individual payslip entry
    payroll_item_id: Mapped[int] = mapped_column(
        primary_key=True, autoincrement=True
    )
    # Link to the parent payroll batch run
    run_id: Mapped[str] = mapped_column(
        ForeignKey("payroll_runs.run_id"), nullable=False
    )
    # Link to the employee receiving this pay
    employee_id: Mapped[str] = mapped_column(
        ForeignKey("employees.employee_id"), nullable=False
    )

    # --- Earnings Breakdown (Numeric 12, 2 allows up to 10 digits + 2 paise decimals) ---

    # Total earnings before deductions: (earned_fixed_pay + overtime_pay + variable_pay)
    gross_pay: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    # Base salary earned after subtracting unpaid leave (Loss of Pay)
    earned_fixed_pay: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    # Additional pay for extra hours worked (applicable for eligible roles)
    overtime_pay: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    # Performance bonus, incentives, or one-off additions
    variable_pay: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )

    # --- Statutory & Other Deductions ---

    # Employee Provident Fund deduction (typically 12% of basic up to ₹15,000 cap)
    pf_employee: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    # Employee State Insurance deduction (0.75% if eligible)
    esi_employee: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    # State Professional Tax deduction based on monthly gross slab
    professional_tax: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    # Income Tax deducted at source (TDS) based on annual tax slabs
    tds: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    # Miscellaneous deductions (such as loan repayments or advances)
    other_deductions: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )

    # --- Summary Totals ---

    # Sum of all employee deductions: (pf + esi + pt + tds + other)
    total_deductions: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    # Final take-home salary transferred to employee: (gross_pay - total_deductions)
    net_pay: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    pf_employer: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        server_default=text("0"),
    )
    esi_employer: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        server_default=text("0"),
    )
    employer_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        server_default=text("0"),
    )

    __table_args__ = (
    UniqueConstraint(
        "run_id",
        "employee_id",
        name="uq_payroll_items_run_employee",
    ),
)
