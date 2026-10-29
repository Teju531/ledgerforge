from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class JournalEntry(Base):
    """Database model for General Ledger Journal Entry headers.

    Stores transaction-level metadata (such as dates, financial period, source,
    and balancing totals) before individual debit and credit line items are linked.
    """

    __tablename__ = "journal_entries"

    # Unique identifier for the journal voucher (e.g., 'JE-2026-0001')
    entry_id: Mapped[str] = mapped_column(
        String(30), primary_key=True
    )
    # The effective date the transaction took place (indexed for fast date-range queries)
    entry_date: Mapped[date] = mapped_column(
        Date, nullable=False, index=True
    )
    # Accounting posting period (e.g., '2026-04' or 'APR-2026')
    posting_period: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    # Financial year for the entry (e.g., 'FY2026-27')
    financial_year: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    # Brief narrative explaining the purpose of this transaction
    description: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    # Module or document type that generated this entry (e.g., 'PAYROLL_RUN', 'INVOICE', 'MANUAL')
    source_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    # Reference ID linking back to the originating document (e.g., 'PR-2026-04' or 'INV-1002')
    source_id: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    # Current lifecycle status of the entry: 'DRAFT', 'POSTED', or 'REVERSED'
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="DRAFT"
    )
    # Total sum of debits across all related lines (must equal total_credit to balance)
    total_debit: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False, default=Decimal("0")
    )
    # Total sum of credits across all related lines (must equal total_debit to balance)
    total_credit: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False, default=Decimal("0")
    )
    # If this is a correcting/cancelling entry, references the original source_id being reversed
    reversal_of_source_id: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    # Username or employee ID of the person who created or posted the entry
    created_by: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    # Timestamp when this journal entry record was saved
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )