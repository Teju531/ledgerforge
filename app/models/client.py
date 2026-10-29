from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Client(Base):
    """Database model for storing customer / client profiles.

    Holds business details, contact information, GSTIN, and billing addresses
    used across invoicing, accounts receivable, and ledger transactions.
    """

    __tablename__ = "clients"

    # Unique identifier for the client (e.g., 'CL-001' or 'CUST-ACME')
    client_id: Mapped[str] = mapped_column(String(30), primary_key=True)

    # Official business or individual client name
    client_name: Mapped[str] = mapped_column(String(150), nullable=False)

    # Primary contact email for billing and communications (optional)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Contact phone number (optional)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)

    # 15-character GST identification number for Indian tax compliance (optional)
    gstin: Mapped[str | None] = mapped_column(String(15), nullable=True)

    # Full postal or billing address for invoices (optional)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Status flag: True if the client is active, False if archived or disabled
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

    # Timestamp recording when this client record was first created
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )