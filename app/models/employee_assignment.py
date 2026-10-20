from datetime import date
from sqlalchemy import Date, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class EmployeeAssignment(Base):
    __tablename__ = "employee_assignments"

    assignment_id: Mapped[str] = mapped_column(
        String(10),
        primary_key=True,
    )

    employee_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        nullable=False,
    )

    effective_from: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    effective_to: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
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

    job_level: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    manager_id: Mapped[str | None] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        nullable=True,
    )

    change_reason: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    __table_args__ = (
        Index("ix_assignments_employee_id", "employee_id"),
        Index("ix_assignments_department_id", "department_id"),
        Index("ix_assignments_role_id", "role_id"),
        Index("ix_assignments_manager_id", "manager_id"),
        Index(
            "ix_assignments_effective_dates",
            "effective_from",
            "effective_to",
        ),
    )
