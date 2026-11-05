# SQLAlchemy schema types and column declarations
from sqlalchemy import Column, Integer, String, Numeric, Boolean

# Declarative Base imported from the application's root models module
from app.models.base import Base


class TaxParameter(Base):
    """
    Database model representing statutory tax calculation constants and thresholds.

    Stores configuration parameters used alongside income tax slabs for payroll withholding,
    such as standard deduction amounts, Section 87A rebate limits, surcharge thresholds,
    and health & education cess percentages across financial years and tax regimes.
    """

    # Explicit SQL table name in the database schema
    __tablename__ = "tax_parameters"

    # Surrogate primary key identifier
    id = Column(Integer, primary_key=True, index=True)

    # Applicable financial year string format, indexed for fast query lookups (e.g., 'FY2026-27')
    financial_year = Column(String(9), nullable=False, index=True)

    # Tax regime identifier (e.g., 'NEW' or 'OLD')
    tax_regime = Column(String(20), nullable=False)

    # Key name of the statutory parameter (e.g., 'STANDARD_DEDUCTION', 'REBATE_87A_LIMIT', 'CESS_RATE')
    parameter_name = Column(String(100), nullable=False)

    # Numerical value assigned to the parameter (monetary amounts or percentage factors)
    parameter_value = Column(Numeric(14, 2), nullable=False)

    # Active status flag indicating whether this parameter rule is currently in effect
    is_active = Column(Boolean, nullable=False, default=True)