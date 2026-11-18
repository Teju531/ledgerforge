
# Standard library imports for date handling
from datetime import date

# FastAPI tools for routing, dependency injection, HTTP exceptions, and query parameters
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

# Local database session provider and authentication dependencies
from app.dependencies import get_db
from app.dependencies_auth import get_current_user
from app.models.user import User

# Service layer operations for retrieving effective structures and historical revisions
from app.services.salary_service import (
    get_structure,
    get_revision_history,
)

# Initialize FastAPI router for salary-related endpoints
router = APIRouter(prefix="/salary", tags=["Salary"])


def authorize_salary_access(
    employee_id: str,
    current_user: User,
):
    """
    Enforce Role-Based Access Control (RBAC) on compensation data.

    Privileged roles (e.g., ADMIN, HR) can inspect any compensation file.
    Standard EMPLOYEE users are restricted to viewing only their own record.
    """
    if (
        current_user.role == "EMPLOYEE"
        and current_user.employee_id != employee_id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only access your own salary information",
        )


@router.get("/{employee_id}/structure")
def read_salary_structure(
    employee_id: str,
    effective_date: date = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Fetch the component-level salary structure active for an employee on a given date.

    Returns the breakdown of earnings (e.g., Basic, HRA, Allowances) with monthly amounts
    and effective validity windows.
    """
    # Enforce permission rules
    authorize_salary_access(employee_id, current_user)

    # Query effective salary components for the target employee and date
    try:
        structures = get_structure(db, employee_id, effective_date)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    # Return 404 if no component mapping exists for the given period
    if not structures:
        raise HTTPException(
            status_code=404,
            detail="No salary structure found for this employee on the requested date",
        )

    # Format and serialize salary component list
    return {
        "employee_id": employee_id,
        "effective_date": effective_date,
        "components": [
            {
                "structure_id": item.structure_id,
                "component_id": item.component_id,
                "component_name": item.component_name,
                "component_type": item.component_type,
                "monthly_amount": item.monthly_amount,
                "effective_from": item.effective_from,
                "effective_to": item.effective_to,
                "revision_id": item.revision_id,
            }
            for item in structures
        ],
    }


@router.get("/{employee_id}/history")
def read_salary_revision_history(
    employee_id: str,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Retrieve chronological compensation adjustment and revision history for an employee.

    Supports database-level pagination using skip and limit.
    """
    # Enforce permission rules
    authorize_salary_access(employee_id, current_user)

    # Query paginated revision logs for the target employee
    try:
        history = get_revision_history(
            db,
            employee_id,
            skip=skip,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    # Format and serialize revision timeline
    return {
        "employee_id": employee_id,
        "history": [
            {
                "revision_id": item.revision_id,
                "effective_from": item.effective_from,
                "revision_reason": item.revision_reason,
                "previous_annual_fixed": item.previous_annual_fixed,
                "new_annual_fixed": item.new_annual_fixed,
                "pct_change": item.pct_change,
                "role_id_after": item.role_id_after,
                "approved_by": item.approved_by,
            }
            for item in history
        ],
    }
