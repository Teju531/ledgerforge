# Import standard library types for date, time, and precise financial arithmetic
from datetime import date, datetime
from decimal import Decimal

# Import SQL column types and constraints from core SQLAlchemy
from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
# Import modern SQLAlchemy 2.0 type-hinted mapping primitives
from sqlalchemy.orm import Mapped, mapped_column

# Import declarative Base class from the local application models package
from app.models.base import Base


class Expense(Base):
    """Database model for vendor expense bills."""

    # Explicit SQL table name in the target database
    __tablename__ = "expenses"
    
    __table_args__ = (
    UniqueConstraint(
        "vendor_id",
        "bill_reference",
        name="uq_expense_vendor_bill_reference",
    ),
)
    # Unique identifier for the expense record (Primary Key)
    expense_id: Mapped[str] = mapped_column(
        String(30), primary_key=True
    )

    # Date on which the expense was incurred or billed
    expense_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    # Foreign key referencing the general ledger chart of accounts for expense classification
    category_account: Mapped[str] = mapped_column(
        ForeignKey("chart_of_accounts.account_code"),
        nullable=False
    )

    # Foreign key referencing the vendor associated with the bill (indexed for fast lookups)
    vendor_id: Mapped[str] = mapped_column(
        ForeignKey("vendors.vendor_id"),
        nullable=False, index=True
    )

    # Invoice or reference number provided on the vendor's bill
    bill_reference: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    # Detailed description or justification of the incurred expense
    description: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    # Foreign key referencing the internal cost center / department incurring the cost
    department_id: Mapped[str] = mapped_column(
        ForeignKey("departments.department_id"),
        nullable=False
    )

    # Base expense subtotal excluding tax (up to 16 digits, 2 decimal places)
    amount_excl_gst: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False
    )

    # Applicable Goods and Services Tax percentage (e.g., 5.00, 12.00, 18.00)
    gst_rate_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    # Calculated tax amount on the bill
    gst_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False
    )

    # Grand total payable including tax (amount_excl_gst + gst_amount)
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False
    )

    # Payment deadline for the invoice
    due_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    # Actual settlement date (populated once payment is executed)
    paid_date: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )

    # Lifecycle state of the bill (e.g., DRAFT, SUBMITTED, APPROVED, PAID)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="DRAFT", index=True
    )

    # Payment channel or method used (e.g., Bank Transfer, Credit Card, Cash)
    payment_mode: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )

    # Foreign key referencing the employee who created/submitted the bill
    submitted_by: Mapped[str] = mapped_column(
        ForeignKey("employees.employee_id"),
        nullable=False
    )

    # Foreign key referencing the manager or admin who authorized payment
    approved_by: Mapped[str | None] = mapped_column(
        ForeignKey("employees.employee_id"),
        nullable=True
    )

    # Reference to the general ledger accrual entry recording the bill liability
    ledger_entry_id: Mapped[str | None] = mapped_column(
        ForeignKey("journal_entries.entry_id"),
        nullable=True
    )

    # Reference to the general ledger entry recording the final payment clearance
    payment_ledger_entry_id: Mapped[str | None] = mapped_column(
        ForeignKey("journal_entries.entry_id"),
        nullable=True
    )

    # Timestamp when the record was initially created in UTC
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )