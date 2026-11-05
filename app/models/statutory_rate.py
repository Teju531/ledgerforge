from sqlalchemy import Column, Integer, String, Numeric, Boolean
from app.models.base import Base


class StatutoryRate(Base):
    __tablename__ = "statutory_rates"

    id = Column(Integer, primary_key=True, index=True)
    financial_year = Column(String(9), nullable=False, index=True)
    component = Column(String(30), nullable=False)
    employee_rate = Column(Numeric(5, 2), nullable=False)
    employer_rate = Column(Numeric(5, 2), nullable=False)
    wage_ceiling = Column(Numeric(14, 2), nullable=True)
    wage_limit = Column(Numeric(14, 2), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
