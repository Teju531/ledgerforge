from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Employee(Base):
    __tablename__ = "employees"

    employee_id: Mapped[str] = mapped_column(
        String(10), primary_key=True
    )

    first_name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    last_name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    full_name: Mapped[str] = mapped_column(
        String(200), nullable=False
    )

    work_email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )

    gender: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    date_of_birth: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    hire_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    exit_date: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )

    employment_status: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    employment_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    department_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("departments.department_id"),
        nullable=False,
    )

    role_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("roles.role_id"),
        nullable=False,
    )

    manager_id: Mapped[str | None] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        nullable=True,
    )

    work_location: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    work_mode: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    highest_education: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    prior_experience_years: Mapped[float] = mapped_column(
        Float, nullable=False
    )

    career_gap_months: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    commute_distance_km: Mapped[float] = mapped_column(
        Float, nullable=False
    )

    pf_applicable: Mapped[str] = mapped_column(
        String(1), nullable=False
    )

    esi_applicable: Mapped[str] = mapped_column(
        String(1), nullable=False
    )

    notice_period_days: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    resignation_date: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )

    exit_type: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )

    exit_reason: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False
    )

    __table_args__ = (
        Index("ix_employees_employment_status", "employment_status"),
        Index("ix_employees_department_id", "department_id"),
        Index("ix_employees_role_id", "role_id"),
        Index("ix_employees_manager_id", "manager_id"),
    )
