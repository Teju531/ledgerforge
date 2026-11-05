# Standard library imports for timestamp recording and exact monetary arithmetic
from datetime import datetime
from decimal import Decimal

# SQLAlchemy 2.0 query execution and session typing
from sqlalchemy import select
from sqlalchemy.orm import Session
# Local ORM models for payroll batches and line-item payslips
from app.models.payroll import PayrollItem, PayrollRun
# Core domain calculation engine for individual employee compensation
from app.services.payroll_calculator import calculate_employee_month
# Payroll input assembly and database-driven configuration loaders
from app.services.payroll_input_service import (
    build_monthly_payroll_inputs,
    get_overtime_eligible_employee_ids,
    load_payroll_tax_configuration,
    load_statutory_configuration,
    load_payroll_parameters_configuration,
)
from app.services.ledger_service import create_journal_entry, reverse_journal_entry


def get_financial_year(period_start):
    """Derive the Indian financial year string (e.g., 'FY2026-27') from a pay period start date."""
    year = period_start.year

    # Financial year runs from April 1 to March 31
    if period_start.month >= 4:
        return f"FY{year}-{str(year + 1)[-2:]}"

    return f"FY{year - 1}-{str(year)[-2:]}"


def process_payroll_run(
    db: Session,
    run_id: str,
    variable_pay_by_employee=None,
    other_deductions_by_employee=None,
):
    """
    Calculate and persist itemized payslips and aggregate totals for a draft payroll run.

    Acquires an exclusive row lock on the target PayrollRun record, enforces
    lifecycle and duplicate execution guards, calculates payslip figures via
    the statutory calculation engine, and atomically commits the batch.
    """

    try:
        # Acquire a pessimistic write lock (SELECT ... FOR UPDATE) to prevent concurrent processing races
        payroll_run = db.execute(
            select(PayrollRun)
            .where(PayrollRun.run_id == run_id)
            .with_for_update()
        ).scalar_one_or_none()

        if payroll_run is None:
            raise ValueError("Payroll run not found")

        # Idempotency guard: return early without side effects if already successfully processed
        if payroll_run.status == "PROCESSED":
            return payroll_run

        # Enforce lifecycle progression: only runs in DRAFT status may be processed
        if payroll_run.status != "DRAFT":
            raise ValueError(
                f"Cannot process payroll in {payroll_run.status} status"
            )

        # Integrity check: verify that no partial or orphan payslips exist for this run
        existing_items = (
            db.query(PayrollItem)
            .filter(PayrollItem.run_id == run_id)
            .count()
        )

        if existing_items:
            raise ValueError(
                "Draft payroll already contains items; refusing duplicate processing"
            )

        period_start = payroll_run.period_start
        period_end = payroll_run.period_end

        # Resolve employee IDs eligible for overtime pay based on effective role assignments
        eligible_ids = get_overtime_eligible_employee_ids(
            db, period_start, period_end
        )

        # Assemble attendance-adjusted salary inputs with optional variable pay and deduction overrides
        inputs = build_monthly_payroll_inputs(
            db=db,
            run_id=run_id,
            period_start=period_start,
            period_end=period_end,
            overtime_eligible_employee_ids=eligible_ids,
            variable_pay_by_employee=variable_pay_by_employee,
            other_deductions_by_employee=other_deductions_by_employee,
        )

        # Load statutory tax slabs and calculation parameters for the applicable financial year
        financial_year = get_financial_year(period_start)

        tax_slabs, tax_parameters = load_payroll_tax_configuration(
            db=db,
            financial_year=financial_year,
        )

        statutory_config = load_statutory_configuration(
            db=db,
            financial_year=financial_year,
        )

        payroll_parameters = load_payroll_parameters_configuration(
            db=db,
            financial_year=financial_year,
        )

        results = []

        # Execute salary calculation rules per individual employee
        for row in inputs:
            result = calculate_employee_month(
                row=row,
                tax_slabs=tax_slabs,
                tax_parameters=tax_parameters,
                statutory_config=statutory_config,
                payroll_parameters=payroll_parameters,
                overtime_eligible=row["overtime_eligible"],
            )

            results.append(result)

        if not results:
            raise ValueError("No eligible employees found for payroll")

        # Persist individual payslip records linked to this payroll run
        for result in results:
            db.add(PayrollItem(**result))

        # Helper to compute exact monetary sum across calculated payslip fields
        total = lambda key: sum(
            (Decimal(str(item[key])) for item in results),
            Decimal("0.00"),
        )

        # Update parent payroll run aggregate metrics and audit fields
        payroll_run.employees_paid = len(results)
        payroll_run.total_gross = total("gross_pay")
        payroll_run.total_deductions = total("total_deductions")
        payroll_run.total_net = total("net_pay")

        payroll_run.total_employer_contributions = (
            total("pf_employer") + total("esi_employer")
        )

        payroll_run.total_employer_cost = total("employer_cost")

        # Stamp processing metadata and advance state machine to PROCESSED
        payroll_run.calculation_version = "TASK7"
        payroll_run.processed_at = datetime.utcnow()
        payroll_run.status = "PROCESSED"

        # Commit all itemized payslips and header updates atomically
        db.commit()
        db.refresh(payroll_run)

        return payroll_run

    except Exception:
        # Guarantee transaction rollback across all payslip inserts and run state modifications
        db.rollback()
        raise

def approve_payroll_run(
    db: Session,
    run_id: str,
    approved_by: str,
):
    """
    Authorize a processed payroll batch and post its balanced double-entry accrual journal entry.

    Acquires an exclusive pessimistic lock, validates batch completeness,
    maps wage components into debit expenses and credit liabilities,
    constructs the ledger entry via `create_journal_entry`, and atomically commits.
    """

    try:
        # Acquire a pessimistic write lock (SELECT ... FOR UPDATE) to serialize approval operations
        payroll_run = db.execute(
            select(PayrollRun)
            .where(PayrollRun.run_id == run_id)
            .with_for_update()
        ).scalar_one_or_none()

        if payroll_run is None:
            raise ValueError("Payroll run not found")

        # Idempotency guard: return existing run if already approved or paid with an active journal entry
        if payroll_run.status in ("APPROVED", "PAID"):
            if payroll_run.journal_entry_id:
                return payroll_run
            raise ValueError("Approved run has no journal entry")

        # State transition validation: batch must have completed calculation (PROCESSED)
        if payroll_run.status != "PROCESSED":
            raise ValueError("Only processed payroll can be approved")

        # Query all individual line-item payslips for this batch
        items = (
            db.query(PayrollItem)
            .filter(PayrollItem.run_id == run_id)
            .all()
        )

        # Ensure all employee payslips are present and match the processed run headcount
        if not items or len(items) != payroll_run.employees_paid:
            raise ValueError("Payroll item count does not match processed run")

        # Helper to compute aggregate financial totals across calculated payslips
        def total(field):
            return sum(
                (Decimal(str(getattr(item, field) or 0)) for item in items),
                Decimal("0.00"),
            )

        # Disallow unmapped miscellaneous deductions pending explicit liability account mapping
        other_deductions = total("other_deductions")

        if other_deductions != 0:
            raise ValueError(
                "Other deductions require an approved liability account mapping"
            )

        # Chart of accounts mapping:
        # Expense debits: 5001 (Fixed), 5002 (OT), 5003 (Variable), 5004 (Employer PF), 5005 (Employer ESI)
        # Liability credits: 2100 (Salaries Payable / Net), 2110 (PF Payable), 2120 (ESI Payable), 2130 (TDS Payable), 2140 (PT Payable)
        amounts = {
            "5001": total("earned_fixed_pay"),
            "5002": total("overtime_pay"),
            "5003": total("variable_pay"),
            "5004": total("pf_employer"),
            "5005": total("esi_employer"),
            "2100": total("net_pay"),
            "2110": total("pf_employee") + total("pf_employer"),
            "2120": total("esi_employee") + total("esi_employer"),
            "2130": total("tds"),
            "2140": total("professional_tax"),
        }

        expense_accounts = {"5001", "5002", "5003", "5004", "5005"}

        lines = []

        # Construct balanced debit and credit journal lines, skipping zero-value accounts
        for account_code, amount in amounts.items():
            if amount == 0:
                continue

            is_expense = account_code in expense_accounts

            lines.append({
                "account_code": account_code,
                "debit": amount if is_expense else Decimal("0.00"),
                "credit": Decimal("0.00") if is_expense else amount,
                "line_description": f"Payroll {run_id}",
            })

        # Generate double-entry journal entry without committing immediately
        journal = create_journal_entry(
            db,
            entry_date=payroll_run.period_end,
            posting_period=payroll_run.period_start.strftime("%Y-%m"),
            financial_year=get_financial_year(payroll_run.period_start),
            description=f"Payroll posting - {run_id}",
            source_type="PAYROLL_RUN",
            source_id=run_id,
            lines=lines,
            created_by=approved_by,
            commit=False,
        )

        # Update payroll run state and link the generated ledger entry
        payroll_run.journal_entry_id = journal.entry_id
        payroll_run.approved_by = approved_by
        payroll_run.approved_at = datetime.utcnow()
        payroll_run.status = "APPROVED"

        # Atomically commit both the journal entry lines and payroll run status transition
        db.commit()
        db.refresh(payroll_run)

        return payroll_run

    except Exception:
        # Roll back uncommitted journal lines and run updates on any failure
        db.rollback()
        raise

def mark_payroll_paid(db, run_id, pay_date=None):
    try:
        payroll_run = db.execute(
            select(PayrollRun)
            .where(PayrollRun.run_id == run_id)
            .with_for_update()
        ).scalar_one_or_none()

        if payroll_run is None:
            raise ValueError("Payroll run not found")

        if payroll_run.status == "PAID":
            return payroll_run

        if payroll_run.status != "APPROVED":
            raise ValueError("Only approved payroll can be marked as paid")

        payroll_run.status = "PAID"
        payroll_run.pay_date = pay_date or payroll_run.period_end
        payroll_run.paid_at = datetime.utcnow()

        db.commit()
        db.refresh(payroll_run)
        return payroll_run

    except Exception:
        db.rollback()
        raise


def reverse_payroll_run(db, run_id, reversal_date, created_by=None):
    try:
        payroll_run = db.execute(
            select(PayrollRun)
            .where(PayrollRun.run_id == run_id)
            .with_for_update()
        ).scalar_one_or_none()

        if payroll_run is None:
            raise ValueError("Payroll run not found")

        if payroll_run.status not in ("APPROVED", "PAID"):
            raise ValueError("Only approved or paid payroll can be reversed")

        if not payroll_run.journal_entry_id:
            raise ValueError("Payroll run has no journal entry")

        reversal = reverse_journal_entry(
            db,
            payroll_run.journal_entry_id,
            reversal_date=reversal_date,
            created_by=created_by,
            commit=False,
        )

        payroll_run.status = "REVERSED"

        db.commit()
        db.refresh(payroll_run)
        return payroll_run

    except Exception:
        db.rollback()
        raise
