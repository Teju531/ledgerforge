from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class InvoiceItem(Base):
    """Database model for individual line items on an invoice.

    Stores the product or service breakdown, quantities, unit prices,
    applicable tax rates, and the specific ledger revenue account credited.
    """

    __tablename__ = "invoice_items"

    # Unique identifier for this line item (e.g., 'ITEM-001')
    item_id: Mapped[str] = mapped_column(String(30), primary_key=True)

    # Foreign key referencing the parent invoice (indexed for fast invoice lookup)
    invoice_id: Mapped[str] = mapped_column(
        ForeignKey("invoices.invoice_id"), nullable=False, index=True
    )

    # Name or description of the product or service provided
    description: Mapped[str] = mapped_column(String(255), nullable=False)

    # Quantity or units billed (e.g., hours worked, items sold)
    quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )

    # Price per single unit before taxes
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False
    )

    # Percentage rate of tax applied to this item (e.g., 18.00 for 18% GST)
    tax_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("0")
    )

    # Total price before tax: quantity * unit_price
    line_subtotal: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False
    )

    # Calculated tax amount for this item: (line_subtotal * tax_rate) / 100
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False
    )

    # Chart of Accounts code to credit for this revenue (e.g., '4001' for Software Services Income)
    income_account_code: Mapped[str] = mapped_column(
        ForeignKey("chart_of_accounts.account_code"), nullable=False
    )