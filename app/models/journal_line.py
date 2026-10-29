from decimal import Decimal

from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class JournalLine(Base):
    """Database model for General Ledger Journal Entry lines.

    Stores the individual debit and credit line items that make up a balanced
    double-entry journal entry (linked to parent `journal_entries`).
    """

    __tablename__ = "journal_lines"

    # Unique identifier for this specific transaction line (e.g., 'JL-2026-0001-01')
    line_id: Mapped[str] = mapped_column(
        String(30), primary_key=True
    )
    # Foreign key referencing the parent journal voucher (indexed for fast lookups)
    entry_id: Mapped[str] = mapped_column(
        ForeignKey("journal_entries.entry_id"), nullable=False, index=True
    )
    # Line sequence number within the voucher (e.g., line 1, line 2, line 3)
    line_no: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    # General ledger account code impacted by this row (e.g., '5001' for Salaries Expense)
    account_code: Mapped[str] = mapped_column(
        ForeignKey("chart_of_accounts.account_code"), nullable=False
    )
    # Debit amount (holds up to 14 digits plus 2 decimal places for paise)
    debit: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False, default=Decimal("0")
    )
    # Credit amount (holds up to 14 digits plus 2 decimal places for paise)
    credit: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False, default=Decimal("0")
    )
    # Department or branch code to track departmental costs (optional)
    cost_center_department_id: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )
    # Specific memo or explanation for this individual line item (optional)
    line_description: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )