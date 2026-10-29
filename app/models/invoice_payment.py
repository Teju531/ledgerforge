from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class InvoicePayment(Base):
    """Database model for customer invoice payments.

    Tracks incoming payments received against issued invoices, the receiving bank account,
    transaction references, and the corresponding general ledger journal entry.
    """

    __tablename__ = "invoice_payments"

    # Unique identifier for the payment transaction (e.g., 'PAY-2026-001')
    payment_id: Mapped[str] = mapped_column(String(30), primary_key=True)

    # Link to the invoice being settled (indexed for fast payment history lookups)
    invoice_id: Mapped[str] = mapped_column(
        ForeignKey("invoices.invoice_id"), nullable=False, index=True
    )

    # Date when the payment was received
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Monetary amount received (up to 14 digits plus 2 decimal places for paise)
    amount: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)

    # General ledger account code for the bank/cash account that received the money
    bank_account_code: Mapped[str] = mapped_column(
        ForeignKey("chart_of_accounts.account_code"), nullable=False
    )

    # External reference number such as UTR, check number, or bank transaction ID (optional)
    reference: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Link to the posted journal voucher in the general ledger (optional)
    journal_entry_id: Mapped[str | None] = mapped_column(
        ForeignKey("journal_entries.entry_id"), nullable=True
    )

    # Timestamp recording when this payment record was created
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )