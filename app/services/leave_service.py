'''THIS FILE IS USED FOR MANAGING LEAVE REQUESTS AND BALANCES IN THE SYSTEM.
IT PROVIDES FUNCTIONS TO COUNT LEAVE DAYS, APPLY FOR LEAVE,
 APPROVE OR REJECT LEAVE REQUESTS, AND UPDATE LEAVE BALANCES ACCORDINGLY.'''
from datetime import date, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.attendance import Attendance
from app.models.holiday import Holiday
from app.models.leave_balance import LeaveBalance
from app.models.leave_request import LeaveRequest
from app.models.leave_type import LeaveType


BALANCE_FIELDS = {
    "CL": ("cl_balance", "cl_used"),
    "SL": ("sl_balance", "sl_used"),
    "EL": ("el_balance", "el_used_fy"),
}


def count_leave_days(
    db: Session,
    start_date: date,
    end_date: date,
    leave_type_code: str,
) -> int:
    """Count leave days, excluding weekends and holidays.

    LOP follows its CSV policy and is counted by calendar day.
    """
    if start_date > end_date:
        raise ValueError("start_date cannot be after end_date")

    if leave_type_code == "LOP":
        return (end_date - start_date).days + 1

    holidays = set(
        db.scalars(
            select(Holiday.holiday_date).where(
                Holiday.holiday_date >= start_date,
                Holiday.holiday_date <= end_date,
            )
        ).all()
    )

    total = 0
    current = start_date

    while current <= end_date:
        if current.weekday() < 5 and current not in holidays:
            total += 1
        current += timedelta(days=1)

    return total


def _latest_balance(
    db: Session,
    employee_id: str,
    lock: bool = False,
) -> LeaveBalance | None:
    """Get the employee's most recent leave balance record."""
    statement = (
        select(LeaveBalance)
        .where(LeaveBalance.employee_id == employee_id)
        .order_by(LeaveBalance.as_of_date.desc())
        .limit(1)
    )

    if lock:
        statement = statement.with_for_update()

    return db.scalar(statement)


def _next_request_id(db: Session) -> str:
    """Generate the next LR-###### request ID."""
    existing_ids = db.scalars(
        select(LeaveRequest.leave_request_id)
    ).all()

    largest_number = 0

    for request_id in existing_ids:
        if request_id.startswith("LR-"):
            try:
                largest_number = max(
                    largest_number,
                    int(request_id[3:]),
                )
            except ValueError:
                continue

    return f"LR-{largest_number + 1:06d}"


def apply_leave(
    db: Session,
    employee_id: str,
    leave_type_code: str,
    start_date: date,
    end_date: date,
    reason: str | None = None,
) -> LeaveRequest:
    """Create a pending leave request."""
    try:
        if start_date > end_date:
            raise ValueError("start_date cannot be after end_date")

        employee_exists = db.scalar(
            select(Attendance.employee_id)
            .where(Attendance.employee_id == employee_id)
            .limit(1)
        )

        if employee_exists is None:
            # Check the employee table as well, even if the employee
            # has no attendance records yet.
            from app.models.employee import Employee

            employee_exists = db.scalar(
                select(Employee.employee_id).where(
                    Employee.employee_id == employee_id
                )
            )

        if employee_exists is None:
            raise ValueError(f"Employee not found: {employee_id}")

        leave_type = db.get(LeaveType, leave_type_code)

        if leave_type is None:
            raise ValueError(
                f"Unknown leave type: {leave_type_code}"
            )

        days = count_leave_days(
            db, start_date, end_date, leave_type_code
        )

        if days <= 0:
            raise ValueError(
                "The selected date range contains no eligible leave days"
            )

        request = LeaveRequest(
            leave_request_id=_next_request_id(db),
            employee_id=employee_id,
            leave_type_code=leave_type_code,
            start_date=start_date,
            end_date=end_date,
            days=float(days),
            reason=reason,
            status="Pending",
            applied_on=date.today(),
        )

        db.add(request)

        balance = _latest_balance(db, employee_id, lock=True)
        if balance is not None:
            balance.pending_days += float(days)

        db.commit()
        db.refresh(request)
        return request

    except Exception:
        db.rollback()
        raise


def approve_leave(
    db: Session,
    leave_request_id: str,
    approver_id: str,
) -> LeaveRequest:
    """Approve a pending request and deduct the appropriate balance."""
    try:
        request = db.scalar(
            select(LeaveRequest)
            .where(LeaveRequest.leave_request_id == leave_request_id)
            .with_for_update()
        )

        if request is None:
            raise ValueError(
                f"Leave request not found: {leave_request_id}"
            )

        if request.status != "Pending":
            raise ValueError(
                f"Cannot approve request with status '{request.status}'"
            )

        leave_type_code = request.leave_type_code
        balance_fields = BALANCE_FIELDS.get(leave_type_code)

        if balance_fields:
            balance = _latest_balance(
                db, request.employee_id, lock=True
            )

            if balance is None:
                raise ValueError(
                    f"No leave balance found for {request.employee_id}"
                )

            balance_field, used_field = balance_fields
            available = float(getattr(balance, balance_field))
            requested = float(request.days)

            if requested > available:
                raise ValueError(
                    f"Insufficient {leave_type_code} balance: "
                    f"available {available}, requested {requested}"
                )

            setattr(
                balance,
                balance_field,
                round(available - requested, 2),
            )

            setattr(
                balance,
                used_field,
                round(
                    float(getattr(balance, used_field)) + requested,
                    2,
                ),
            )

        request.status = "Approved"
        request.approver_id = approver_id
        request.decided_on = date.today()

        balance = _latest_balance(
            db, request.employee_id, lock=True
        )
        if balance is not None:
            balance.pending_days = max(
                0.0,
                float(balance.pending_days) - float(request.days),
            )

        db.commit()
        db.refresh(request)
        return request

    except Exception:
        db.rollback()
        raise


def reject_leave(
    db: Session,
    leave_request_id: str,
    approver_id: str,
) -> LeaveRequest:
    """Reject a pending request without deducting paid-leave balance."""
    try:
        request = db.scalar(
            select(LeaveRequest)
            .where(LeaveRequest.leave_request_id == leave_request_id)
            .with_for_update()
        )

        if request is None:
            raise ValueError(
                f"Leave request not found: {leave_request_id}"
            )

        if request.status != "Pending":
            raise ValueError(
                f"Cannot reject request with status '{request.status}'"
            )

        request.status = "Rejected"
        request.approver_id = approver_id
        request.decided_on = date.today()

        balance = _latest_balance(
            db, request.employee_id, lock=True
        )
        if balance is not None:
            balance.pending_days = max(
                0.0,
                float(balance.pending_days) - float(request.days),
            )

        db.commit()
        db.refresh(request)
        return request

    except Exception:
        db.rollback()
        raise
