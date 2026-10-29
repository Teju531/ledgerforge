from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Invoice(Base):
    """Database model for customer invoices.

    Stores invoice headers, payment terms, tax totals, paid amounts,
    and links to client profiles and general ledger journal vouchers.
    """

    __tablename__ = "invoices"

    # Unique invoice identifier (e.g., 'INV-2026-001')
    invoice_id: Mapped[str] = mapped_column(String(30), primary_key=True)

    # Link to the customer being billed (indexed for quick lookup by client)
    client_id: Mapped[str] = mapped_column(
        ForeignKey("clients.client_id"), nullable=False, index=True
    )

    # Date the invoice was officially issued
    invoice_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Payment deadline date for the client
    due_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Current lifecycle state: 'DRAFT', 'SENT', 'PAID', 'PARTIALLY_PAID', 'OVERDUE', or 'CANCELLED'
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="DRAFT", index=True
    )

    # Total amount of billable items before applying taxes
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False, default=Decimal("0")
    )

    # Total tax charged on the invoice (e.g., GST)
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False, default=Decimal("0")
    )

    # Grand total payable by the customer (subtotal + tax_amount)
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False, default=Decimal("0")
    )

    # Cumulative amount received from the customer so far (used to calculate balance due)
    amount_paid: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False, default=Decimal("0")
    )

    # Foreign key referencing the general ledger journal voucher posted for this invoice (optional)
    journal_entry_id: Mapped[str | None] = mapped_column(
        ForeignKey("journal_entries.entry_id"), nullable=True
    )

    # Timestamp recording when this invoice record was created in the system
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )