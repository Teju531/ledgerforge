# Standard library imports for temporal and precise numeric types
from datetime import date, datetime
from decimal import Decimal

# SQLAlchemy schema definitions, types, and constraints
from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
# SQLAlchemy 2.0 type-annotated declarative primitives
from sqlalchemy.orm import Mapped, mapped_column

# Declarative Base imported from the application's root models module
from app.models.base import Base


class PayrollRun(Base):
    """Database model tracking a monthly payroll processing batch."""

    # Explicit SQL table name in the database schema
    __tablename__ = "payroll_runs"

    # Primary identifier for the payroll execution batch (e.g., 'PR-2026-11')
    run_id: Mapped[str] = mapped_column(
        String(30),
        primary_key=True,
    )

    # Start date of the wage settlement period (e.g., first day of the calendar month)
    period_start: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    # End date of the wage settlement period (e.g., last day of the calendar month)
    period_end: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    # Lifecycle state machine: DRAFT -> PROCESSED -> APPROVED -> PAID
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="DRAFT",
        server_default=text("'DRAFT'"),
    )

    # Audit timestamp when the payroll batch was initialized in the system
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    # Username or employee ID of the user who initiated the calculation batch
    run_by: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    # Scheduled or actual date when net salaries are disbursed to employees
    pay_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    # Exact timestamp when the salary disbursement transaction was completed
    paid_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    # Total headcount of employees included and paid in this batch
    employees_paid: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    # Aggregate gross earnings across all employees before any deductions
    total_gross: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    # Aggregate deductions withheld from employee earnings (PF, ESI, PT, TDS, etc.)
    total_deductions: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    # Aggregate net take-home salary disbursed to employees (total_gross - total_deductions)
    total_net: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    # Aggregate statutory contributions paid by the employer (e.g., employer PF, employer ESI)
    total_employer_contributions: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        server_default=text("0"),
    )

    # Total cost to company (CTC) for this payroll batch (total_gross + total_employer_contributions)
    total_employer_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        server_default=text("0"),
    )

    # Client/API idempotency token to avoid duplicate processing of the same batch request
    idempotency_key: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        unique=True,
    )

    # Reference to the general ledger journal entry posted upon payroll authorization
    journal_entry_id: Mapped[str | None] = mapped_column(
        String(30),
        ForeignKey("journal_entries.entry_id"),
        nullable=True,
        unique=True,
    )

    # User ID or email of the manager/approver who finalized the run
    approved_by: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    # Exact timestamp when the payroll run was authorized and approved
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    # Timestamp indicating when background salary computation completed
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    # Version identifier for the tax/salary engine logic used (e.g., 'v2026.1')
    calculation_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )


class PayrollItem(Base):
    """Database model storing individual monthly payslip details."""

    # Explicit SQL table name in the database schema
    __tablename__ = "payroll_items"

    # Auto-incrementing surrogate primary key for line item identification
    payroll_item_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    # Foreign key referencing the parent payroll batch
    run_id: Mapped[str] = mapped_column(
        ForeignKey("payroll_runs.run_id"),
        nullable=False,
    )

    # Foreign key referencing the employee receiving the payslip
    employee_id: Mapped[str] = mapped_column(
        ForeignKey("employees.employee_id"),
        nullable=False,
    )

    # Total gross compensation earned during the period (earned_fixed + overtime + variable)
    gross_pay: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Prorated base/fixed pay earned based on actual days worked in the month
    earned_fixed_pay: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Additional compensation paid for approved overtime hours
    overtime_pay: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Performance bonuses, commissions, or discretionary variable payouts
    variable_pay: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Statutory Employee Provident Fund (EPF) deduction withheld from salary
    pf_employee: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Statutory Employee State Insurance (ESIC) deduction withheld from salary
    esi_employee: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # State-mandated professional tax deduction
    professional_tax: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Tax Deducted at Source (withholding income tax)
    tds: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Miscellaneous deductions (e.g., unpaid advances, equipment recovery)
    other_deductions: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Sum of all employee deductions withheld (pf + esi + pt + tds + other)
    total_deductions: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Net take-home earnings payable to the employee (gross_pay - total_deductions)
    net_pay: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Employer Provident Fund contribution (statutory employer liability)
    pf_employer: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        server_default=text("0"),
    )

    # Employer State Insurance contribution (statutory employer liability)
    esi_employer: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        server_default=text("0"),
    )

    # Total employer expenditure for this employee (gross_pay + pf_employer + esi_employer)
    employer_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        server_default=text("0"),
    )

    # Ensure an employee receives at most one payslip per payroll run
    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "employee_id",
            name="uq_payroll_items_run_employee",
        ),
    )