from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class SalaryStructure(Base):
    __tablename__ = "salary_structures"

    structure_id: Mapped[str] = mapped_column(
        String(20), primary_key=True
    )
    employee_id: Mapped[str] = mapped_column(
        ForeignKey("employees.employee_id"),
        nullable=False,
        index=True,
    )
    component_id: Mapped[str] = mapped_column(
        ForeignKey("salary_components.component_id"),
        nullable=False,
    )
    component_name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )
    component_type: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    monthly_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    effective_from: Mapped[date] = mapped_column(
        Date, nullable=False, index=True
    )
    effective_to: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )
    revision_id: Mapped[str] = mapped_column(
        ForeignKey("salary_revisions.revision_id"),
        nullable=False,
    )