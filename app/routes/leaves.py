from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.models.leave_request import LeaveRequest
from app.schemas.leave import (
    LeaveApplyRequest,
    LeaveDecisionRequest,
    LeaveResponse,
)
from app.services.leave_service import (
    apply_leave,
    approve_leave,
    reject_leave,
)

router = APIRouter(
    prefix="/leaves",
    tags=["Leaves"],
)


@router.post("/", response_model=LeaveResponse, status_code=201)
def create_leave(
    payload: LeaveApplyRequest,
    db: Session = Depends(get_db),
):
    try:
        return apply_leave(
            db=db,
            employee_id=payload.employee_id,
            leave_type_code=payload.leave_type_code,
            start_date=payload.start_date,
            end_date=payload.end_date,
            reason=payload.reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{request_id}", response_model=LeaveResponse)
def get_leave(
    request_id: str,
    db: Session = Depends(get_db),
):
    request = db.get(LeaveRequest, request_id)

    if request is None:
        raise HTTPException(
            status_code=404,
            detail="Leave request not found",
        )

    return request


@router.post("/{request_id}/approve", response_model=LeaveResponse)
def approve_leave_route(
    request_id: str,
    payload: LeaveDecisionRequest,
    db: Session = Depends(get_db),
):
    try:
        return approve_leave(
            db=db,
            leave_request_id=request_id,
            approver_id=payload.approver_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{request_id}/reject", response_model=LeaveResponse)
def reject_leave_route(
    request_id: str,
    payload: LeaveDecisionRequest,
    db: Session = Depends(get_db),
):
    try:
        return reject_leave(
            db=db,
            leave_request_id=request_id,
            approver_id=payload.approver_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/", response_model=list[LeaveResponse])
def list_leaves(
    employee_id: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    statement = select(LeaveRequest)

    if employee_id:
        statement = statement.where(
            LeaveRequest.employee_id == employee_id
        )

    if status:
        statement = statement.where(
            LeaveRequest.status == status
        )

    statement = statement.order_by(
        LeaveRequest.start_date.desc(),
        LeaveRequest.leave_request_id,
    )

    return db.scalars(statement).all()
