# FastAPI routing, dependency injection, and HTTP status exceptions
from fastapi import APIRouter, Depends, HTTPException
# SQLAlchemy select construct and database session type
from sqlalchemy import select
from sqlalchemy.orm import Session

# Local database session provider and authentication dependencies
from app.dependencies import get_db
from app.dependencies_auth import get_current_user, require_roles
# Domain models for users and leave requests
from app.models.user import User
from app.models.leave_request import LeaveRequest
# Pydantic schemas for request validation and response serialization
from app.schemas.leave import (
    LeaveApplyRequest,
    LeaveDecisionRequest,
    LeaveResponse,
)
# Core service layer functions managing leave lifecycle actions
from app.services.leave_service import (
    apply_leave,
    approve_leave,
    reject_leave,
)

# Initialize FastAPI router for leave management operations
router = APIRouter(
    prefix="/leaves",
    tags=["Leaves"],
)


def authorize_leave_access(
    employee_id: str,
    current_user: User,
):
    """
    Enforce data access authorization rules for leave records.

    Privileged roles (ADMIN, HR) can inspect any leave request,
    while standard EMPLOYEE accounts are strictly confined to their own records.
    """
    if (
        current_user.role == "EMPLOYEE"
        and current_user.employee_id != employee_id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only access your own leave requests",
        )


# Submit a leave application:
# Standard employees apply for themselves; ADMIN and HR can submit on behalf of any employee.
@router.post("/", response_model=LeaveResponse, status_code=201)
def create_leave(
    payload: LeaveApplyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Submit a new leave request.

    Enforces that standard employees can only submit for their own employee_id,
    while administrators and HR personnel may submit for any employee.
    """
    if current_user.role == "EMPLOYEE":
        employee_id = current_user.employee_id
    else:
        employee_id = payload.employee_id

    try:
        # Delegate leave balance verification and insertion to the service layer
        return apply_leave(
            db=db,
            employee_id=employee_id,
            leave_type_code=payload.leave_type_code,
            start_date=payload.start_date,
            end_date=payload.end_date,
            reason=payload.reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# View a specific leave request:
# Restricted to the request owner, HR, or ADMIN.
@router.get("/{request_id}", response_model=LeaveResponse)
def get_leave(
    request_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Fetch an individual leave request by primary key.
    Enforces authorization checks to prevent unauthorized access across employees.
    """
    leave_request = db.get(LeaveRequest, request_id)

    if leave_request is None:
        raise HTTPException(
            status_code=404,
            detail="Leave request not found",
        )

    # Validate that the caller has permission to view this request
    authorize_leave_access(
        leave_request.employee_id,
        current_user,
    )

    return leave_request


# Approve a pending leave request: restricted to HR and ADMIN roles
@router.post("/{request_id}/approve", response_model=LeaveResponse)
def approve_leave_route(
    request_id: str,
    payload: LeaveDecisionRequest,
    current_user: User = Depends(require_roles("ADMIN", "HR")),
    db: Session = Depends(get_db),
):
    """
    Authorize and approve a pending leave request.
    Stamps the approver employee ID and triggers leave balance updates.
    """
    try:
        return approve_leave(
            db=db,
            leave_request_id=request_id,
            approver_id=current_user.employee_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Reject a pending leave request: restricted to HR and ADMIN roles
@router.post("/{request_id}/reject", response_model=LeaveResponse)
def reject_leave_route(
    request_id: str,
    payload: LeaveDecisionRequest,
    current_user: User = Depends(require_roles("ADMIN", "HR")),
    db: Session = Depends(get_db),
):
    """
    Reject a pending leave request and restore any provisionally held leave balances.
    """
    try:
        return reject_leave(
            db=db,
            leave_request_id=request_id,
            approver_id=current_user.employee_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Query and list leave requests:
# HR and ADMIN can list requests across all employees or filter by a specific employee.
# Standard employees are strictly confined to querying their own records.
@router.get("/", response_model=list[LeaveResponse])
def list_leaves(
    employee_id: str | None = None,
    status: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Retrieve a filtered list of leave requests.

    Supports filtering by target status and employee ID (for privileged roles).
    Orders results chronologically descending by start date.
    """
    statement = select(LeaveRequest)

    # Confine standard employees to their own employee ID regardless of parameters
    if current_user.role == "EMPLOYEE":
        statement = statement.where(
            LeaveRequest.employee_id == current_user.employee_id
        )
    elif employee_id:
        statement = statement.where(
            LeaveRequest.employee_id == employee_id
        )

    # Optional status filter (e.g., 'PENDING', 'APPROVED', 'REJECTED')
    if status:
        statement = statement.where(
            LeaveRequest.status == status
        )

    # Order newest leaves first, breaking ties with request ID
    statement = statement.order_by(
        LeaveRequest.start_date.desc(),
        LeaveRequest.leave_request_id,
    )

    return db.scalars(statement).all()