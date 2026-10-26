from datetime import date
from sqlalchemy import Date, Float, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class LeaveRequest(Base):
    __tablename__ = "leave_requests"

    leave_request_id: Mapped[str] = mapped_column(
        String(30), primary_key=True
    )
    employee_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        nullable=False,
    )
    leave_type_code: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("leave_types.leave_type_code"),
        nullable=False,
    )
    start_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )
    end_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )
    days: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    reason: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    applied_on: Mapped[date] = mapped_column(
        Date, nullable=False
    )
    approver_id: Mapped[str | None] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        nullable=True,
    )
    decided_on: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )

    __table_args__ = (
        Index(
            "ix_leave_requests_employee_status",
            "employee_id",
            "status",
        ),
        Index(
            "ix_leave_requests_dates",
            "start_date",
            "end_date",
        ),
    )
