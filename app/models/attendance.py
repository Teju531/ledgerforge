from datetime import date, time

from sqlalchemy import (
    Date,
    Float,
    ForeignKey,
    Index,
    String,
    Time,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Attendance(Base):
    __tablename__ = "attendance"

    attendance_id: Mapped[str] = mapped_column(
        String(20), primary_key=True
    )

    employee_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        nullable=False,
    )

    attendance_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    weekday: Mapped[str] = mapped_column(
        String(3), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    leave_type_code: Mapped[str | None] = mapped_column(
        String(20),
        ForeignKey("leave_types.leave_type_code"),
        nullable=True,
    )

    check_in: Mapped[time | None] = mapped_column(
        Time, nullable=True
    )

    check_out: Mapped[time | None] = mapped_column(
        Time, nullable=True
    )

    hours_worked: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    overtime_hours: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    late_flag: Mapped[str | None] = mapped_column(
        String(1), nullable=True
    )

    source: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    data_quality_flag: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )

    department_id: Mapped[str | None] = mapped_column(
        String(10),
        ForeignKey("departments.department_id"),
        nullable=True,
    )

    __table_args__ = (
        Index(
            "ix_attendance_employee_date",
            "employee_id",
            "attendance_date",
        ),
        Index(
            "ix_attendance_date_status",
            "attendance_date",
            "status",
        ),
    )
