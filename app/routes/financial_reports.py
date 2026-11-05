# Standard library imports for date handling
from datetime import date

# FastAPI tools for routing, dependency injection, HTTP exception handling, and query parameters
from fastapi import APIRouter, Depends, HTTPException, Query
# SQLAlchemy database session type
from sqlalchemy.orm import Session

# Local database session provider and role-based access control dependencies
from app.dependencies import get_db
from app.dependencies_auth import require_roles

# Service layer operations generating financial statements
from app.services.financial_reports_service import (
    get_trial_balance,
    get_profit_loss,
    get_balance_sheet,
)

# Instantiate API router tagged for financial reporting endpoints
router = APIRouter(
    prefix="/reports",
    tags=["Financial Reports"],
)


@router.get("/trial-balance")
def trial_balance(
    start_date: date = Query(...),
    end_date: date = Query(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("ADMIN", "HR")),
):
    """
    Generate the Trial Balance report covering a specified accounting period.

    Verifies debits equal credits across all postable leaf accounts in the Chart of Accounts.
    Restricted to ADMIN and HR users.
    """
    try:
        return get_trial_balance(db, start_date, end_date)
    except ValueError as exc:
        # Catch business logic validation errors (such as start_date > end_date)
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/profit-loss")
def profit_loss(
    start_date: date = Query(...),
    end_date: date = Query(...),
    department_id: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("ADMIN", "HR")),
):
    """
    Generate the Profit & Loss statement (Income Statement) for a date range.

    Computes net revenue, operating expenses, and net profit from posted entries,
    with an optional cost-center department filter. Restricted to ADMIN and HR users.
    """
    try:
        return get_profit_loss(db, start_date, end_date, department_id)
    except ValueError as exc:
        # Catch invalid date interval errors
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/balance-sheet")
def balance_sheet(
    as_of_date: date = Query(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("ADMIN", "HR")),
):
    """
    Generate the Balance Sheet statement reflecting financial position as of a cutoff date.

    Summarizes cumulative assets, liabilities, and equity balances from posted general
    ledger journal entries. Restricted to ADMIN and HR users.
    """
    return get_balance_sheet(db, as_of_date)