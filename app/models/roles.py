from sqlalchemy import Boolean, ForeignKey, Index, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base


class Role(Base):
    __tablename__ = "roles"

    role_id: Mapped[str] = mapped_column(
        String(10),
        primary_key=True,
    )

    department_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("departments.department_id"),
        nullable=False,
    )

    role_title: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    level: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    grade: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    band_min_annual: Mapped[float] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    band_mid_annual: Mapped[float] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    band_max_annual: Mapped[float] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    overtime_eligible: Mapped[str] = mapped_column(
        String(1),
        nullable=False,
    )

    band_year: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    __table_args__ = (
        Index("ix_roles_department_id", "department_id"),
    )
