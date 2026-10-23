from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base


class SalaryRevision(Base):
    __tablename__ = "salary_revisions"

    revision_id: Mapped[str] = mapped_column(
        String(20), primary_key=True
    )
    employee_id: Mapped[str] = mapped_column(
        ForeignKey("employees.employee_id"), nullable=False, index=True
    )
    effective_from: Mapped[date] = mapped_column(
        Date, nullable=False, index=True
    )
    revision_reason: Mapped[str] = mapped_column(
        String(100), nullable=False
    )
    previous_annual_fixed: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    new_annual_fixed: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    pct_change: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2), nullable=True
    )
    role_id_after: Mapped[str | None] = mapped_column(
        ForeignKey("roles.role_id"), nullable=True
    )
    approved_by: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False
    )