# Import SQL column types and constraints from core SQLAlchemy
from sqlalchemy import Boolean, ForeignKey, Integer, String
# Import modern SQLAlchemy 2.0 type-hinted mapping primitives
from sqlalchemy.orm import Mapped, mapped_column

# Import declarative Base class from the local application models package
from app.models.base import Base


class Vendor(Base):
    """Database model for vendor profiles and procurement accounting defaults."""

    # Explicit SQL table name in the target database
    __tablename__ = "vendors"

    # Unique identifier for the vendor (Primary Key)
    vendor_id: Mapped[str] = mapped_column(
        String(30), primary_key=True
    )

    # Full legal or operating name of the vendor (Required)
    vendor_name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    # Foreign key referencing the general ledger chart of accounts for default expense allocation
    primary_expense_account: Mapped[str] = mapped_column(
        ForeignKey("chart_of_accounts.account_code"),
        nullable=False
    )

    # Standard payment credit period in days (e.g., 15, 30, 45, 60 days)
    payment_terms_days: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    # Vendor operating/billing city (Optional)
    city: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    # Goods and Services Tax / Tax Identification Number (Optional)
    gst_registration: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )

    # Status flag indicating if the vendor is currently active for transactions (Defaults to True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )