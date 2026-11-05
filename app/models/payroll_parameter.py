# SQLAlchemy schema types and column declarations
from sqlalchemy import Boolean, Column, Integer, Numeric, String

# Declarative Base imported from the application's root database module
from app.models.base import Base


class PayrollParameter(Base):
    """
    Database model representing global payroll and statutory calculation parameters.

    Stores configurable rate multipliers, thresholds, ceiling amounts, and constant
    coefficients used during monthly payroll batch generation across financial years.
    """

    # Explicit SQL table name in the relational schema
    __tablename__ = "payroll_parameters"

    # Surrogate primary key identifier
    id = Column(Integer, primary_key=True, index=True)

    # Applicable financial year string format, indexed for lookup queries (e.g., 'FY2026-27')
    financial_year = Column(String(9), nullable=False, index=True)

    # Unique configuration parameter identifier (e.g., 'STANDARD_DEDUCTION', 'PT_THRESHOLD')
    parameter_name = Column(String(100), nullable=False)

    # Numerical value assigned to the parameter (supports monetary amounts and percentages)
    parameter_value = Column(Numeric(14, 2), nullable=False)

    # Active status flag indicating whether the parameter rule is currently in effect
    is_active = Column(Boolean, nullable=False, default=True)