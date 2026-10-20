from sqlalchemy import Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Department(Base):
    __tablename__ = "departments"

    department_id: Mapped[str] = mapped_column(
        String(10),
        primary_key=True,
    )

    department_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    cost_center: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    __table_args__ = (
        Index("ix_departments_department_name", "department_name"),
        Index("ix_departments_cost_center", "cost_center"),
    )
