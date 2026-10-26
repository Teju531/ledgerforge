from datetime import date
from sqlalchemy import Date, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base


class LeaveBalance(Base):
    __tablename__ = "leave_balances"

    employee_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        primary_key=True,
    )
    as_of_date: Mapped[date] = mapped_column(
        Date, primary_key=True
    )
    financial_year: Mapped[str] = mapped_column(
        String(10), nullable=False
    )
    cl_entitlement: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    cl_used: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    cl_balance: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    sl_entitlement: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    sl_used: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    sl_balance: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    el_used_fy: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    el_balance: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    pending_days: Mapped[float] = mapped_column(
        Float, nullable=False
    )
