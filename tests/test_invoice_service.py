from decimal import Decimal
from datetime import date
# Import the invoice calculation utility function being tested
from app.services.invoice_service import calculate_invoice_totals


def test_calculate_invoice_totals_with_gst():
    """Verify invoice calculations (subtotal, GST, and grand total) across multiple line items.

    Test scenario:
      Item 1: 2 units * ₹1,000.00 = ₹2,000.00 subtotal | 18% GST = ₹360.00
      Item 2: 1 unit  * ₹500.00   = ₹500.00 subtotal   | 18% GST = ₹90.00

    Expected summary:
      Subtotal:   ₹2,000.00 + ₹500.00  = ₹2,500.00
      Tax (18%):  ₹360.00 + ₹90.00     = ₹450.00
      Grand Total: ₹2,500.00 + ₹450.00 = ₹2,950.00
    """
    # 1. Define sample invoice items with unit prices and tax rates
    items = [
        {
            "quantity": 2,
            "unit_price": Decimal("1000.00"),
            "tax_rate": Decimal("18"),
        },
        {
            "quantity": 1,
            "unit_price": Decimal("500.00"),
            "tax_rate": Decimal("18"),
        },
    ]

    # 2. Run the calculation function
    subtotal, tax, total = calculate_invoice_totals(items)

    # 3. Assert exact matches up to two decimal places (paise)
    assert subtotal == Decimal("2500.00")
    assert tax == Decimal("450.00")
    assert total == Decimal("2950.00")


from app.services.invoice_service import refresh_invoice_status


def test_invoice_status_becomes_partially_paid():
    class FakeInvoice:
        status = "SENT"
        total_amount = Decimal("1000.00")
        amount_paid = Decimal("400.00")
        due_date = date(2026, 12, 31)
        journal_entry_id = "JE-TEST"

    invoice = FakeInvoice()

    assert refresh_invoice_status(invoice, date(2026, 10, 30)) == "PARTIALLY_PAID"

import pytest
from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models.base import Base
from app.models.client import Client
from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.chart_of_account import ChartOfAccount
from app.models.journal_entry import JournalEntry
from app.models.journal_line import JournalLine
from app.services.invoice_service import post_invoice, record_payment


@pytest.fixture
def invoice_db():
    """Pytest fixture providing an isolated, in-memory SQLite database populated with standard test accounts and a draft invoice."""
    # Ensure all model tables are registered with Base metadata
    import app.models

    # Create an in-memory SQLite engine that shares state across threads for testing
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        # 1. Seed essential Chart of Accounts entries required for invoice posting
        accounts = [
            ChartOfAccount(
                account_code="1100",
                account_name="Accounts Receivable",
                account_type="ASSET",
                normal_balance="DEBIT",
                is_group="N",
                is_active="Y",
            ),
            ChartOfAccount(
                account_code="1001",
                account_name="Bank - Operating Account",
                account_type="ASSET",
                normal_balance="DEBIT",
                is_group="N",
                is_active="Y",
            ),
            ChartOfAccount(
                account_code="2200",
                account_name="GST Output Payable",
                account_type="LIABILITY",
                normal_balance="CREDIT",
                is_group="N",
                is_active="Y",
            ),
            ChartOfAccount(
                account_code="4001",
                account_name="Software Services Revenue",
                account_type="INCOME",
                normal_balance="CREDIT",
                is_group="N",
                is_active="Y",
            ),
        ]
        db.add_all(accounts)

        # 2. Seed a sample client record
        db.add(Client(client_id="C-001", client_name="Test Client"))
        db.flush()

        # 3. Seed a sample DRAFT invoice
        db.add(
            Invoice(
                invoice_id="INV-TEST-001",
                client_id="C-001",
                invoice_date=date(2026, 10, 1),
                due_date=date(2026, 11, 1),
                status="DRAFT",
                subtotal=Decimal("0"),
                tax_amount=Decimal("0"),
                total_amount=Decimal("0"),
                amount_paid=Decimal("0"),
            )
        )

        # 4. Seed an invoice line item (₹1,000 subtotal + 18% GST = ₹1,180 total)
        db.add(
            InvoiceItem(
                item_id="ITEM-TEST-001",
                invoice_id="INV-TEST-001",
                description="Software services",
                quantity=Decimal("1"),
                unit_price=Decimal("1000"),
                tax_rate=Decimal("18"),
                line_subtotal=Decimal("1000"),
                tax_amount=Decimal("180"),
                income_account_code="4001",
            )
        )
        db.commit()

        # Pass active session to test functions
        yield db

    # Teardown: clean up database tables and close engine connection after test runs
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_post_invoice_creates_balanced_journal(invoice_db):
    """Verify that posting an invoice transitions status to SENT and creates a balanced general ledger journal entry."""
    # Post draft invoice to ledger
    invoice = post_invoice(invoice_db, "INV-TEST-001")

    # Confirm invoice state updates
    assert invoice.status == "SENT"
    assert invoice.total_amount == Decimal("1180.00")
    assert invoice.journal_entry_id is not None

    # Verify that the generated JournalEntry header debits equal credits
    entry = invoice_db.get(JournalEntry, invoice.journal_entry_id)
    assert entry.total_debit == entry.total_credit == Decimal("1180.00")

    # Verify that individual debit and credit lines balance out exactly to ₹1,180.00
    lines = invoice_db.scalars(
        select(JournalLine).where(
            JournalLine.entry_id == invoice.journal_entry_id
        )
    ).all()

    assert sum(line.debit for line in lines) == Decimal("1180.00")
    assert sum(line.credit for line in lines) == Decimal("1180.00")


def test_draft_invoice_without_items_cannot_post(invoice_db):
    """Verify that an invoice cannot be posted if it contains no line items."""
    # Delete line items to make invoice empty
    invoice_db.delete(
        invoice_db.get(InvoiceItem, "ITEM-TEST-001")
    )
    invoice_db.commit()

    # Posting must raise a ValueError and remain in DRAFT status
    with pytest.raises(ValueError, match="at least one item"):
        post_invoice(invoice_db, "INV-TEST-001")

    invoice = invoice_db.get(Invoice, "INV-TEST-001")
    assert invoice.status == "DRAFT"
    assert invoice.journal_entry_id is None


def test_partial_payment_reduces_balance(invoice_db):
    """Verify that recording a partial payment updates amount_paid, outstanding balance, and sets status to PARTIALLY_PAID."""
    # Post invoice first so it can receive payments (Total: ₹1,180.00)
    post_invoice(invoice_db, "INV-TEST-001")

    # Record partial payment of ₹500.00
    record_payment(
        invoice_db,
        "INV-TEST-001",
        payment_id="PAY-TEST-001",
        payment_date=date(2026, 10, 15),
        amount=Decimal("500"),
    )

    # Validate remaining balance (₹1,180.00 - ₹500.00 = ₹680.00) and status update
    invoice = invoice_db.get(Invoice, "INV-TEST-001")
    assert invoice.amount_paid == Decimal("500.00")
    assert invoice.total_amount - invoice.amount_paid == Decimal("680.00")
    assert invoice.status == "PARTIALLY_PAID"


def test_overpayment_is_rejected(invoice_db):
    """Verify that attempting to pay more than the outstanding total raises an error and gets blocked."""
    # Post invoice (Total due: ₹1,180.00)
    post_invoice(invoice_db, "INV-TEST-001")

    # Attempting to record ₹1,200.00 (which exceeds ₹1,180.00) must raise ValueError
    with pytest.raises(ValueError, match="cannot exceed"):
        record_payment(
            invoice_db,
            "INV-TEST-001",
            payment_id="PAY-TEST-002",
            payment_date=date(2026, 10, 15),
            amount=Decimal("1200"),
        )


from app.services.invoice_service import cancel_invoice


def test_cancelled_invoice_cannot_be_posted(invoice_db):
    invoice = invoice_db.get(Invoice, "INV-TEST-001")
    invoice.status = "CANCELLED"
    invoice_db.commit()

    with pytest.raises(ValueError, match="Only draft invoices"):
        post_invoice(invoice_db, "INV-TEST-001")

    assert invoice.journal_entry_id is None


def test_cancelling_draft_invoice_does_not_post(invoice_db):
    invoice = cancel_invoice(
        invoice_db,
        "INV-TEST-001",
        cancellation_date=date(2026, 10, 30),
    )

    assert invoice.status == "CANCELLED"
    assert invoice.journal_entry_id is None

    entries = invoice_db.scalars(select(JournalEntry)).all()
    assert entries == []

def test_full_payment_marks_invoice_paid(invoice_db):
    """Verify that paying the entire invoice balance updates status to PAID.

    Scenario:
      1. Post test invoice INV-TEST-001 (Total due: ₹1,180.00).
      2. Record a full settlement payment of ₹1,180.00.
      3. Ensure amount_paid equals ₹1,180.00 and status updates to 'PAID'.
    """
    from datetime import date
    from decimal import Decimal
    from app.models.invoice import Invoice
    from app.services.invoice_service import post_invoice, record_payment

    db = invoice_db
    # Post the draft invoice so it enters the ledger and is ready for payment
    post_invoice(db, "INV-TEST-001")

    # Record full payment matching the total invoice amount exactly
    record_payment(
        db,
        "INV-TEST-001",
        payment_id="PAY-FULL-TEST",
        payment_date=date.today(),
        amount=Decimal("1180.00"),
    )

    # Reload invoice from the database to check updated state
    invoice = db.get(Invoice, "INV-TEST-001")
    assert invoice.status == "PAID"
    assert invoice.amount_paid == Decimal("1180.00")


def test_unpaid_invoice_becomes_overdue(invoice_db):
    """Verify that an unpaid posted invoice transitions to OVERDUE once its due date passes.

    Scenario:
      1. Post draft invoice (sets status to SENT).
      2. Backdate due_date to yesterday.
      3. Run refresh_invoice_status against today's date.
      4. Ensure status transitions to 'OVERDUE'.
    """
    from datetime import date, timedelta
    from app.models.invoice import Invoice
    from app.services.invoice_service import (
        post_invoice,
        refresh_invoice_status,
    )

    db = invoice_db
    # Post invoice to ledger (initial status is SENT)
    post_invoice(db, "INV-TEST-001")

    # Simulate due date passing by setting it 1 day in the past
    invoice = db.get(Invoice, "INV-TEST-001")
    invoice.due_date = date.today() - timedelta(days=1)

    # Re-evaluate invoice status against current date
    refresh_invoice_status(invoice, today=date.today())

    # Should now be marked OVERDUE because amount_paid is 0 and due_date has elapsed
    assert invoice.status == "OVERDUE"


def test_cancelling_posted_invoice_creates_reversal(invoice_db):
    """Verify that cancelling a posted invoice marks it CANCELLED and posts a reversal entry.

    Scenario:
      1. Post invoice INV-TEST-001 and capture its initial journal entry ID.
      2. Cancel the invoice as of today.
      3. Confirm invoice status is set to 'CANCELLED'.
      4. Verify that an equal-and-opposite reversal journal entry was created in the ledger.
    """
    from datetime import date
    from app.models.invoice import Invoice
    from app.models.journal_entry import JournalEntry
    from app.services.invoice_service import post_invoice, cancel_invoice

    db = invoice_db
    # Post invoice to generate original ledger journal entry
    post_invoice(db, "INV-TEST-001")

    invoice = db.get(Invoice, "INV-TEST-001")
    original_entry_id = invoice.journal_entry_id

    # Cancel the invoice; this triggers an automatic ledger reversal entry
    cancel_invoice(
        db,
        "INV-TEST-001",
        cancellation_date=date.today(),
    )

    # Refresh invoice state from session
    db.refresh(invoice)

    # Query general ledger for the reversal entry referencing the original journal entry
    reversal = (
        db.query(JournalEntry)
        .filter(JournalEntry.reversal_of_source_id == original_entry_id)
        .first()
    )

    # Confirm invoice is cancelled and balancing reversal entry exists
    assert invoice.status == "CANCELLED"
    assert reversal is not None