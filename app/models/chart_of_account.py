from sqlalchemy import Boolean, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ChartOfAccount(Base):
    """Database model for the Chart of Accounts (COA).

    Stores the master list of all financial accounts used to track
    assets, liabilities, equity, revenues, and expenses in the ledger.
    """

    __tablename__ = "chart_of_accounts"

    # Unique identifier for the account (e.g., '1100' for Cash, '5001' for Salaries)
    account_code: Mapped[str] = mapped_column(
        String(20), primary_key=True
    )
    # Human-readable name of the account (e.g., 'Bank Account', 'Provident Fund Payable')
    account_name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )
    # High-level accounting category: 'ASSET', 'LIABILITY', 'EQUITY', 'INCOME', or 'EXPENSE'
    account_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )
    # Natural accounting balance: 'DEBIT' or 'CREDIT'
    normal_balance: Mapped[str] = mapped_column(
        String(10), nullable=False
    )
    # Parent account code for hierarchical nesting (None if this is a top-level category)
    parent_code: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )
    # Flag indicating whether this is a summary header/folder ('Y') or a postable entry account ('N')
    is_group: Mapped[str] = mapped_column(
        String(1), nullable=False, default="N"
    )
    # Financial statement mapping: 'BALANCE_SHEET' or 'INCOME_STATEMENT'
    statement: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )
    # Active status: 'Y' if the account is currently in use, 'N' if archived/disabled
    is_active: Mapped[str] = mapped_column(
        String(1), nullable=False, default="Y"
    )