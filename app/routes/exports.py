"""
Tabular Data Export Routes (CSV & Excel).

Provides RBAC-protected REST endpoints for exporting full datasets and incremental
delta changes (`since` timestamp) across Employees, Payroll Runs/Items, and General
Ledger Journal Entries/Lines. Delegates serialization and streaming response generation
to `create_export_response`.
"""

# Standard library imports for date and timestamp query filtering
from datetime import date, datetime

# FastAPI routing, dependency injection, and query parameter validation
from fastapi import APIRouter, Depends, Query
# SQLAlchemy query builder and database session typing
from sqlalchemy import select
from sqlalchemy.orm import Session

# Local database session provider and role-based access control dependencies
from app.dependencies import get_db
from app.dependencies_auth import require_roles
# Domain ORM models for employee directory, payroll batches, and general ledger
from app.models.employee import Employee
from app.models.payroll import PayrollRun, PayrollItem
from app.models.journal_entry import JournalEntry
from app.models.journal_line import JournalLine
from app.models.user import User
# Shared tabular export response builder (CSV / XLSX)
from app.services.export_service import create_export_response

# Instantiate API router tagged for bulk and incremental data exports
router = APIRouter(prefix="/exports", tags=["Data Exports"])


def employee_rows(db: Session, start_date=None, end_date=None, since=None):
    """
    Query Employee records with optional hire-date range and incremental creation filters.

    Dynamically reflects all table columns on the Employee model to build flat
    dictionary records ready for tabular export.
    """
    stmt = select(Employee)

    if start_date:
        stmt = stmt.where(Employee.hire_date >= start_date)

    if end_date:
        stmt = stmt.where(Employee.hire_date <= end_date)

    if since:
        stmt = stmt.where(Employee.created_at >= since)

    employees = db.scalars(stmt.order_by(Employee.employee_id)).all()

    return [
        {
            column.name: getattr(employee, column.name)
            for column in Employee.__table__.columns
        }
        for employee in employees
    ]


def payroll_rows(db: Session, start_date=None, end_date=None, since=None):
    """
    Query denormalized PayrollRun and PayrollItem records via a left outer join.

    Namespaces parent run attributes with `run_` and child line-item attributes
    with `item_` to prevent column collisions (e.g., `run_id`, `status`) in flat files.
    """
    stmt = (
        select(PayrollRun, PayrollItem)
        .outerjoin(
            PayrollItem,
            PayrollRun.run_id == PayrollItem.run_id,
        )
    )

    # Filter overlapping payroll periods using interval intersection logic
    if start_date:
        stmt = stmt.where(PayrollRun.period_end >= start_date)

    if end_date:
        stmt = stmt.where(PayrollRun.period_start <= end_date)

    if since:
        stmt = stmt.where(PayrollRun.created_at >= since)

    results = db.execute(
        stmt.order_by(PayrollRun.period_start, PayrollRun.run_id)
    ).all()

    rows = []

    for run, item in results:
        row = {
            f"run_{column.name}": getattr(run, column.name)
            for column in PayrollRun.__table__.columns
        }

        # Populate child item fields or fill with None if the batch has no line items yet
        if item:
            row.update({
                f"item_{column.name}": getattr(item, column.name)
                for column in PayrollItem.__table__.columns
            })
        else:
            row.update({
                f"item_{column.name}": None
                for column in PayrollItem.__table__.columns
            })

        rows.append(row)

    return rows


def ledger_rows(db: Session, start_date=None, end_date=None, since=None):
    """
    Query denormalized JournalEntry headers and JournalLine splits via a left outer join.

    Prefixes header fields with `entry_` and split fields with `line_` to produce a
    flat general ledger extract suitable for external accounting audits or BI tools.
    """
    stmt = (
        select(JournalEntry, JournalLine)
        .outerjoin(
            JournalLine,
            JournalEntry.entry_id == JournalLine.entry_id,
        )
    )

    if start_date:
        stmt = stmt.where(JournalEntry.entry_date >= start_date)

    if end_date:
        stmt = stmt.where(JournalEntry.entry_date <= end_date)

    if since:
        stmt = stmt.where(JournalEntry.created_at >= since)

    results = db.execute(
        stmt.order_by(JournalEntry.entry_date, JournalEntry.entry_id)
    ).all()

    rows = []

    for entry, line in results:
        row = {
            f"entry_{column.name}": getattr(entry, column.name)
            for column in JournalEntry.__table__.columns
        }

        # Populate journal split attributes or pad with None for unlined entry headers
        if line:
            row.update({
                f"line_{column.name}": getattr(line, column.name)
                for column in JournalLine.__table__.columns
            })
        else:
            row.update({
                f"line_{column.name}": None
                for column in JournalLine.__table__.columns
            })

        rows.append(row)

    return rows


# ---------------------------------------------------------------------------
# Employee Exports (Accessible to ADMIN and HR)
# ---------------------------------------------------------------------------

@router.get("/employees")
def export_employees(
    format: str = Query("csv"),
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR")),
):
    """Download a full or hire-date-filtered employee master export (CSV or XLSX)."""
    rows = employee_rows(db, start_date, end_date)

    return create_export_response(
        rows, "employees_export", format
    )


@router.get("/employees/changes")
def export_employee_changes(
    since: datetime = Query(...),
    format: str = Query("csv"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR")),
):
    """Download incremental employee records created on or after the `since` timestamp."""
    rows = employee_rows(db, since=since)

    return create_export_response(
        rows, "employee_changes", format
    )


# ---------------------------------------------------------------------------
# Payroll Exports (Accessible to ADMIN and HR)
# ---------------------------------------------------------------------------

@router.get("/payroll")
def export_payroll(
    format: str = Query("csv"),
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR")),
):
    """Download a flattened export of payroll runs and employee line items (CSV or XLSX)."""
    rows = payroll_rows(db, start_date, end_date)

    return create_export_response(
        rows, "payroll_export", format
    )


@router.get("/payroll/changes")
def export_payroll_changes(
    since: datetime = Query(...),
    format: str = Query("csv"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR")),
):
    """Download incremental payroll batch records created on or after the `since` timestamp."""
    rows = payroll_rows(db, since=since)

    return create_export_response(
        rows, "payroll_changes", format
    )


# ---------------------------------------------------------------------------
# General Ledger Exports (Restricted strictly to ADMIN)
# ---------------------------------------------------------------------------

@router.get("/ledger")
def export_ledger(
    format: str = Query("csv"),
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    """Download a flattened export of general ledger journal entries and splits (CSV or XLSX)."""
    rows = ledger_rows(db, start_date, end_date)

    return create_export_response(
        rows, "ledger_export", format
    )


@router.get("/ledger/changes")
def export_ledger_changes(
    since: datetime = Query(...),
    format: str = Query("csv"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    """Download incremental general ledger entries created on or after the `since` timestamp."""
    rows = ledger_rows(db, since=since)

    return create_export_response(
        rows, "ledger_changes", format
    )