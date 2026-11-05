# Standard library import for precise decimal monetary representation
from decimal import Decimal

# FastAPI routing, dependency injection, and HTTP status exception primitives
from fastapi import APIRouter, Depends, HTTPException
# SQLAlchemy query constructs and database session typing
from sqlalchemy import select
from sqlalchemy.orm import Session

# Local database session provider and role-based access control dependencies
from app.dependencies import get_db
from app.dependencies_auth import require_roles
# Domain models for payroll batches and line-item compensation records
from app.models.payroll import PayrollItem, PayrollRun

# Instantiate API router tagged for compliance and statutory deduction reporting
router = APIRouter(
    prefix="/reports",
    tags=["Statutory Reports"],
)

# Standard zero monetary baseline constant for Decimal summations
ZERO = Decimal("0.00")

# Allowed terminal lifecycle states eligible for generating official compliance reports
FINAL_STATUSES = {"APPROVED", "PAID", "completed"}


def get_finalized_payroll(db: Session, run_id: str):
    """
    Retrieve and validate an approved or disbursed payroll batch and its line items.

    Ensures that report calculations are performed exclusively on finalized payroll
    runs to prevent generating compliance reports against draft or unapproved data.
    """
    payroll_run = db.get(PayrollRun, run_id)

    # Return 404 if the requested payroll batch does not exist
    if payroll_run is None:
        raise HTTPException(
            status_code=404,
            detail="Payroll run not found",
        )

    # Block report generation if the payroll run is still in DRAFT or PROCESSED state
    if payroll_run.status not in FINAL_STATUSES:
        raise HTTPException(
            status_code=409,
            detail="Reports are available only for approved or paid payroll runs",
        )

    # Fetch all employee payroll line items associated with this batch, sorted by employee ID
    items = db.scalars(
        select(PayrollItem)
        .where(PayrollItem.run_id == run_id)
        .order_by(PayrollItem.employee_id)
    ).all()

    return payroll_run, items


def money_total(items, field: str) -> Decimal:
    """
    Compute the aggregate Decimal sum for a specified numeric attribute across items,
    treating None values as zero.
    """
    return sum(
        (getattr(item, field) or ZERO for item in items),
        ZERO,
    )


@router.get("/pf/{run_id}")
def get_pf_report(
    run_id: str,
    current_user=Depends(require_roles("ADMIN", "HR")),
    db: Session = Depends(get_db),
):
    """
    Generate employee-wise and employer-wise Provident Fund (PF) compliance report.

    Aggregates statutory employee deductions and employer matching contributions
    across the finalized payroll run for regulatory challan filing and auditing.
    """
    payroll_run, items = get_finalized_payroll(db, run_id)

    # Calculate aggregate PF contributions across all employees in the batch
    employee_total = money_total(items, "pf_employee")
    employer_total = money_total(items, "pf_employer")

    return {
        "report": "PF",
        "run_id": payroll_run.run_id,
        "period_start": payroll_run.period_start,
        "period_end": payroll_run.period_end,
        "status": payroll_run.status,
        "employee_count": len(items),
        "totals": {
            "employee_pf": employee_total,
            "employer_pf": employer_total,
            "total_pf": employee_total + employer_total,
        },
        "employees": [
            {
                "employee_id": item.employee_id,
                "employee_pf": item.pf_employee,
                "employer_pf": item.pf_employer,
            }
            for item in items
        ],
    }


@router.get("/esi/{run_id}")
def get_esi_report(
    run_id: str,
    current_user=Depends(require_roles("ADMIN", "HR")),
    db: Session = Depends(get_db),
):
    """
    Generate employee-wise and employer-wise Employee State Insurance (ESI) report.

    Compiles employee contributions and employer statutory shares to support
    statutory return preparations and monthly compliance reconciliations.
    """
    payroll_run, items = get_finalized_payroll(db, run_id)

    # Calculate aggregate ESI contributions across eligible payroll items
    employee_total = money_total(items, "esi_employee")
    employer_total = money_total(items, "esi_employer")

    return {
        "report": "ESI",
        "run_id": payroll_run.run_id,
        "period_start": payroll_run.period_start,
        "period_end": payroll_run.period_end,
        "status": payroll_run.status,
        "employee_count": len(items),
        "totals": {
            "employee_esi": employee_total,
            "employer_esi": employer_total,
            "total_esi": employee_total + employer_total,
        },
        "employees": [
            {
                "employee_id": item.employee_id,
                "employee_esi": item.esi_employee,
                "employer_esi": item.esi_employer,
            }
            for item in items
        ],
    }


@router.get("/tds/{run_id}")
def get_tds_report(
    run_id: str,
    current_user=Depends(require_roles("ADMIN", "HR")),
    db: Session = Depends(get_db),
):
    """
    Generate employee-wise Tax Deducted at Source (TDS / Income Tax) withholding report.

    Provides total withheld income tax figures for the payroll period to facilitate
    monthly tax remittance and quarterly Form 24Q filing requirements.
    """
    payroll_run, items = get_finalized_payroll(db, run_id)

    # Compute total TDS withheld across the entire payroll batch
    tds_total = money_total(items, "tds")

    return {
        "report": "TDS",
        "run_id": payroll_run.run_id,
        "period_start": payroll_run.period_start,
        "period_end": payroll_run.period_end,
        "status": payroll_run.status,
        "employee_count": len(items),
        "totals": {
            "total_tds": tds_total,
        },
        "employees": [
            {
                "employee_id": item.employee_id,
                "tds": item.tds,
            }
            for item in items
        ],
    }