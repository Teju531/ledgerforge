from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.client import Client
from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.invoice_payment import InvoicePayment
from app.services.ledger_service import create_journal_entry
from app.services.ledger_service import reverse_journal_entry
# Financial precision constants (rounds to nearest paisa)
CENT = Decimal("0.01")
ZERO = Decimal("0.00")

# Standard Chart of Accounts codes
RECEIVABLES = "1100"   # Accounts Receivable (Asset account representing money owed by clients)
DEFAULT_BANK = "1001"  # Default Operating Bank Account
GST_PAYABLE = "2200"   # GST Output Liability Account (Taxes collected to pay government)


def money(value):
    """Helper function to round any value to 2 decimal places using standard round-half-up."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_invoice_totals(items):
    """Calculate the subtotal, total GST, and grand total for a list of invoice items."""
    subtotal = ZERO
    tax_total = ZERO

    for item in items:
        quantity = Decimal(str(item["quantity"]))
        unit_price = money(item["unit_price"])
        tax_rate = Decimal(str(item.get("tax_rate", 0)))

        # Validation rules: Quantities must be positive, prices non-negative, and tax within 0-100%
        if quantity <= 0 or unit_price < 0:
            raise ValueError("Quantity must be positive and price cannot be negative.")
        if not ZERO <= tax_rate <= Decimal("100"):
            raise ValueError("Tax rate must be between 0 and 100.")

        # Line item math: price * quantity, then apply tax percentage
        line_subtotal = money(quantity * unit_price)
        line_tax = money(line_subtotal * tax_rate / Decimal("100"))

        subtotal += line_subtotal
        tax_total += line_tax

    # Normalize to 2 decimal places
    subtotal = money(subtotal)
    tax_total = money(tax_total)
    return subtotal, tax_total, money(subtotal + tax_total)


def refresh_invoice_status(invoice, today=None):
    """Update the invoice's lifecycle status based on payments received and the due date."""
    today = today or date.today()
    total = money(invoice.total_amount)
    paid = money(invoice.amount_paid)

    # Cancelled invoices keep their status
    if invoice.status == "CANCELLED":
        return invoice.status

    # Status rules:
    # 1. PAID: Full balance cleared
    # 2. PARTIALLY_PAID: Partial payment received
    # 3. OVERDUE: No payment received and past due date
    # 4. SENT: Posted to ledger and awaiting payment
    if paid >= total and total > ZERO:
        invoice.status = "PAID"
    elif paid > ZERO:
        invoice.status = "PARTIALLY_PAID"
    elif invoice.journal_entry_id:
        invoice.status = "OVERDUE" if invoice.due_date < today else "SENT"

    return invoice.status


def post_invoice(db: Session, invoice_id: str, *, created_by=None):
    """Post a draft invoice: calculates totals, records it in the general ledger, and marks it SENT."""
    # 1. Fetch and validate invoice state
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise ValueError("Invoice not found.")

    if invoice.status != "DRAFT":
        raise ValueError("Only draft invoices can be posted.")

    if invoice.journal_entry_id:
        raise ValueError("Invoice has already been posted.")

    # 2. Fetch all line items linked to this invoice
    items = db.scalars(
        select(InvoiceItem).where(InvoiceItem.invoice_id == invoice_id)
    ).all()

    if not items:
        raise ValueError("An invoice must contain at least one item.")

    # 3. Calculate financial totals
    subtotal, tax_total, total = calculate_invoice_totals([
        {
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "tax_rate": item.tax_rate,
        }
        for item in items
    ])

    # 4. Build balanced double-entry lines using 'line_description':
    # Debit: Accounts Receivable (1100) for the full invoice total
    lines = [
        {
            "account_code": RECEIVABLES,
            "debit": total,
            "credit": ZERO,
            "line_description": f"Receivable for {invoice_id}",
        }
    ]

    # Credit: Respective income accounts for each item's subtotal
    # Credit: GST Output Liability (2200) for the tax portion
    for item in items:
        line_subtotal = money(Decimal(str(item.quantity)) * Decimal(str(item.unit_price)))
        line_tax = money(line_subtotal * Decimal(str(item.tax_rate)) / Decimal("100"))
        lines.append({
            "account_code": item.income_account_code,
            "debit": ZERO,
            "credit": line_subtotal,
            "line_description": item.description,
        })
        if line_tax > ZERO:
            lines.append({
                "account_code": GST_PAYABLE,
                "debit": ZERO,
                "credit": line_tax,
                "line_description": f"GST for {item.description}",
            })

    # 5. Create and post the journal entry voucher in the ledger
    entry = create_journal_entry(
        db,
        entry_date=invoice.invoice_date,
        posting_period=invoice.invoice_date.strftime("%Y-%m"),
        financial_year=(
            f"FY{invoice.invoice_date.year}-{str(invoice.invoice_date.year + 1)[-2:]}"
            if invoice.invoice_date.month >= 4
            else f"FY{invoice.invoice_date.year - 1}-{str(invoice.invoice_date.year)[-2:]}"
        ),
        description=f"Sales invoice {invoice_id}",
        source_type="INVOICE",
        source_id=invoice_id,
        lines=lines,
        created_by=created_by,
    )

    # 6. Update the invoice with final amounts, ledger reference ID, and set status to SENT
    invoice.subtotal = subtotal
    invoice.tax_amount = tax_total
    invoice.total_amount = total
    invoice.journal_entry_id = entry.entry_id
    invoice.status = "SENT"

    db.commit()
    db.refresh(invoice)
    return invoice


def record_payment(
    db: Session,
    invoice_id: str,
    *,
    payment_id: str,
    payment_date: date,
    amount,
    bank_account_code=DEFAULT_BANK,
    reference=None,
    created_by=None,
):
    """Record an incoming customer payment, post the bank journal entry, and reconcile the invoice."""
    # 1. Fetch invoice and verify it is eligible for payment
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise ValueError("Invoice not found.")
    if invoice.status in {"DRAFT", "CANCELLED"} or not invoice.journal_entry_id:
        raise ValueError("Only posted invoices can receive payments.")

    amount = money(amount)
    outstanding = money(invoice.total_amount) - money(invoice.amount_paid)

    # 2. Validate payment amount (must be positive and cannot overpay)
    if amount <= ZERO:
        raise ValueError("Payment must be greater than zero.")
    if amount > outstanding:
        raise ValueError("Payment cannot exceed the outstanding balance.")

    # 3. Create the payment transaction record
    payment = InvoicePayment(
        payment_id=payment_id,
        invoice_id=invoice_id,
        payment_date=payment_date,
        amount=amount,
        bank_account_code=bank_account_code,
        reference=reference,
    )
    db.add(payment)
    db.flush()

    # 4. Post payment journal entry to the general ledger using 'line_description':
    # - Debit: Bank Account (money received increases bank balance)
    # - Credit: Accounts Receivable (reduces customer's outstanding balance)
    entry = create_journal_entry(
        db,
        entry_date=payment_date,
        posting_period=payment_date.strftime("%Y-%m"),
        financial_year=(
            f"FY{payment_date.year}-{str(payment_date.year + 1)[-2:]}"
            if payment_date.month >= 4
            else f"FY{payment_date.year - 1}-{str(payment_date.year)[-2:]}"
        ),
        description=f"Payment for invoice {invoice_id}",
        source_type="INVOICE_PAYMENT",
        source_id=payment_id,
        lines=[
            {
                "account_code": bank_account_code,
                "debit": amount,
                "credit": ZERO,
                "line_description": f"Receipt for {invoice_id}",
            },
            {
                "account_code": RECEIVABLES,
                "debit": ZERO,
                "credit": amount,
                "line_description": f"Reduce receivable for {invoice_id}",
            },
        ],
        created_by=created_by,
    )

    # 5. Link journal voucher, update cumulative amount paid, and refresh status
    payment.journal_entry_id = entry.entry_id
    invoice.amount_paid = money(Decimal(str(invoice.amount_paid)) + amount)
    refresh_invoice_status(invoice, payment_date)

    db.commit()
    db.refresh(invoice)
    return payment


from sqlalchemy import select

def get_receivables(db: Session):
    """Return outstanding invoice balances grouped by client."""
    rows = db.execute(
        select(Client, Invoice)
        .join(Invoice, Invoice.client_id == Client.client_id)
        .where(
            Invoice.journal_entry_id.is_not(None),
            Invoice.status.in_(["SENT", "PARTIALLY_PAID", "OVERDUE"]),
        )
        .order_by(Client.client_name, Invoice.due_date)
    ).all()

    result = []
    for client, invoice in rows:
        balance_due = money(invoice.total_amount) - money(invoice.amount_paid)
        if balance_due > ZERO:
            result.append({
                "client_id": client.client_id,
                "client_name": client.client_name,
                "invoice_id": invoice.invoice_id,
                "due_date": invoice.due_date,
                "total_amount": money(invoice.total_amount),
                "amount_paid": money(invoice.amount_paid),
                "balance_due": balance_due,
            })

    return result

def cancel_invoice(db: Session, invoice_id: str, *, cancellation_date: date, created_by=None):
    """Cancel an invoice by either updating its draft status or reversing its general ledger journal entry.

    Workflow:
    - If the invoice is in DRAFT: Simply updates status to CANCELLED (no ledger entries exist yet).
    - If the invoice was POSTED: Reverses the corresponding journal entry and sets status to CANCELLED.
    - Prevents cancellation if payments have already been collected against the invoice.
    """
    # 1. Fetch invoice and ensure it exists
    invoice = db.get(Invoice, invoice_id)

    if invoice is None:
        raise ValueError("Invoice not found.")

    # Guard: Prevent cancelling an already cancelled invoice
    if invoice.status == "CANCELLED":
        raise ValueError("Invoice is already cancelled.")

    # 2. Case A: If invoice is still a DRAFT, cancel directly without touching the ledger
    if invoice.status == "DRAFT":
        invoice.status = "CANCELLED"
        db.commit()
        db.refresh(invoice)
        return invoice

    # 3. Case B: If invoice was posted, ensure a valid journal entry ID is linked
    if invoice.journal_entry_id is None:
        raise ValueError("Invoice has no ledger entry to reverse.")

    # Safeguard: Do not allow cancellation if customer payments have already been applied
    if money(invoice.amount_paid) > ZERO:
        raise ValueError(
            "Invoice has payments. Refund or reverse the payments before cancellation."
        )

    # 4. Post an equal-and-opposite reversal entry to cancel out Receivables, Revenue, and GST
    reverse_journal_entry(
        db,
        invoice.journal_entry_id,
        reversal_date=cancellation_date,
        created_by=created_by,
    )

    # 5. Mark the invoice as CANCELLED and commit changes to the database
    invoice.status = "CANCELLED"
    db.commit()
    db.refresh(invoice)
    return invoice