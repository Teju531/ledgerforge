# SQLAlchemy schema types and column declarations
from sqlalchemy import Column, Integer, String, Numeric, Boolean

# Declarative Base imported from the application's root models module
from app.models.base import Base


class TaxSlab(Base):
    """
    Database model representing income tax slab brackets.

    Stores progressive taxation rates across distinct financial years
    and tax regimes (e.g., 'NEW' vs 'OLD').
    """

    # Explicit SQL table name in the database schema
    __tablename__ = "tax_slabs"

    # Surrogate primary key identifier
    id = Column(Integer, primary_key=True, index=True)

    # Applicable financial year string format, indexed for lookup queries (e.g., 'FY2026-27')
    financial_year = Column(String(9), nullable=False, index=True)

    # Tax regime identifier (e.g., 'NEW' or 'OLD')
    tax_regime = Column(String(20), nullable=False)

    # Lower income boundary threshold for the bracket (inclusive)
    lower_limit = Column(Numeric(14, 2), nullable=False)

    # Upper income boundary threshold (nullable for the highest open-ended slab bracket)
    upper_limit = Column(Numeric(14, 2), nullable=True)

    # Marginal tax percentage applicable to taxable income within this slab bracket
    tax_rate = Column(Numeric(5, 2), nullable=False)

    # Active status flag indicating whether the slab rule is currently eligible for computation
    is_active = Column(Boolean, nullable=False, default=True)