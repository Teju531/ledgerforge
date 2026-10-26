from datetime import date

from sqlalchemy import Boolean, Date, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Holiday(Base):
    __tablename__ = "holidays"

    holiday_date: Mapped[date] = mapped_column(
        Date, primary_key=True
    )
    holiday_name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )
    holiday_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    weekday: Mapped[str] = mapped_column(
        String(10), nullable=False
    )
    falls_on_weekend: Mapped[str] = mapped_column(
        String(1), nullable=False
    )
    calendar_note: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )
