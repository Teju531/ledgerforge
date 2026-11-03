# Import Decimal arithmetic tools and half-up rounding for precise financial calculations
from decimal import Decimal, ROUND_HALF_UP
from app.models.employee import Employee
from app.services.ledger_service import create_journal_entry
# Import query construction primitives and Session type annotations from SQLAlchemy
from sqlalchemy import select
from sqlalchemy.orm import Session

# Import relevant database models for operations
from app.models import Expense, Vendor


def money(value):
    """Convert and quantize arbitrary numeric or string values into standard 2-decimal currency Decimals."""
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def validate_bill_amounts(amount_excl_gst, gst_rate_percent, gst_amount, total_amount):
    """Verify that invoice amounts are positive, GST percentages are valid, and math balances."""

    # Quantize inputs to uniform currency precision
    amount = money(amount_excl_gst)
    gst_rate = Decimal(str(gst_rate_percent))
    gst = money(gst_amount)
    total = money(total_amount)

    # Ensure expense subtotal is strictly positive
    if amount <= 0:
        raise ValueError("Expense amount must be greater than zero.")

    # Guard against invalid tax percentages outside standard range
    if gst_rate < 0 or gst_rate > 100:
        raise ValueError("GST rate must be between 0 and 100.")

    # Calculate expected tax amount and check for rounding or calculation discrepancies
    expected_gst = money(amount * gst_rate / Decimal("100"))

    if gst != expected_gst:
        raise ValueError(
            f"GST amount mismatch. Expected {expected_gst}, received {gst}."
        )

    # Ensure subtotal plus tax equals declared total amount exactly
    if total != amount + gst:
        raise ValueError("Total amount must equal expense amount plus GST.")


def submit_expense(
    db: Session,
    *,
    expense_id: str,
    expense_date,
    category_account: str,
    vendor_id: str,
    bill_reference: str,
    description: str,
    department_id: str,
    amount_excl_gst,
    gst_rate_percent,
    gst_amount,
    total_amount,
    due_date,
    submitted_by: str,
):
    """Validate vendor details, amounts, and duplicate invoices, then persist a new SUBMITTED expense bill."""

    try:
        # Verify that the referenced vendor exists in the database
        vendor = db.get(Vendor, vendor_id)

        if vendor is None:
            raise ValueError(f"Vendor {vendor_id} does not exist.")

        # Disallow expense billing against deactivated vendor accounts
        if not vendor.is_active:
            raise ValueError(f"Vendor {vendor_id} is inactive.")

        # Check for existing invoices using the same vendor ID and reference number to prevent duplicate billing
        duplicate = db.scalar(
            select(Expense).where(
                Expense.vendor_id == vendor_id,
                Expense.bill_reference == bill_reference,
            )
        )

        if duplicate:
            raise ValueError(
                f"Bill {bill_reference} already exists for vendor {vendor_id}."
            )

        # Validate math integrity across subtotal, tax rate, tax total, and final invoice sum
        validate_bill_amounts(
            amount_excl_gst,
            gst_rate_percent,
            gst_amount,
            total_amount,
        )

        # Instantiate new Expense record with initial SUBMITTED workflow status
        expense = Expense(
            expense_id=expense_id,
            expense_date=expense_date,
            category_account=category_account,
            vendor_id=vendor_id,
            bill_reference=bill_reference,
            description=description,
            department_id=department_id,
            amount_excl_gst=money(amount_excl_gst),
            gst_rate_percent=Decimal(str(gst_rate_percent)),
            gst_amount=money(gst_amount),
            total_amount=money(total_amount),
            due_date=due_date,
            status="SUBMITTED",
            submitted_by=submitted_by,
        )

        # Stage instance, commit database transaction, and refresh loaded model attributes
        db.add(expense)
        db.commit()
        db.refresh(expense)

        return expense

    except Exception:
        # Roll back uncommitted changes on validation or database failure to preserve session integrity
        db.rollback()
        raise

def approve_expense(
    db: Session,
    *,
    expense_id: str,
    approved_by: str,
):
    """Approve a submitted expense, generate ledger journal entries, and link the records."""

    try:
        # 1. Fetch the target expense record from the database.
        expense = db.get(Expense, expense_id)

        if expense is None:
            raise ValueError(f"Expense {expense_id} not found.")

        # 2. Enforce workflow state machine: only SUBMITTED bills are eligible for approval.
        if expense.status != "SUBMITTED":
            raise ValueError(
                f"Cannot approve expense with status {expense.status}."
            )

        # 3. Segregation of duties: disallow self-approval of submitted expense claims.
        if expense.submitted_by == approved_by:
            raise ValueError(
                "The person who submitted the bill cannot approve it."
            )

        # 4. Verify that the approving user exists as a valid employee record.
        approver = db.get(Employee, approved_by)

        if approver is None:
            raise ValueError(f"Approver {approved_by} does not exist.")

        # 5. Build double-entry accounting journal lines (Base Expense Debit + AP Credit).
        lines = [
            # Debit: Cost center expense category account (exclusive of tax)
            {
                "account_code": expense.category_account,
                "debit": expense.amount_excl_gst,
                "credit": Decimal("0"),
                "cost_center_department_id": expense.department_id,
                "line_description": expense.description,
            },
            # Credit: Accounts Payable liability account (2001) for the full bill amount
            {
                "account_code": "2001",
                "debit": Decimal("0"),
                "credit": expense.total_amount,
                "cost_center_department_id": expense.department_id,
                "line_description": "Accounts Payable",
            },
        ]

        # Conditionally debit GST Input Tax Credit (1200) when tax is incurred.
        if expense.gst_amount > 0:
            lines.insert(
                1,
                {
                    "account_code": "1200",
                    "debit": expense.gst_amount,
                    "credit": Decimal("0"),
                    "cost_center_department_id": expense.department_id,
                    "line_description": "GST Input Credit",
                },
            )

        # 6. Post the balanced general ledger transaction (using April-March fiscal year cycle).
        journal = create_journal_entry(
            db,
            entry_date=expense.expense_date,
            posting_period=expense.expense_date.strftime("%Y-%m"),
            financial_year=str(
                expense.expense_date.year
                if expense.expense_date.month >= 4
                else expense.expense_date.year - 1
            ),
            description=f"Expense bill {expense.bill_reference}",
            source_type="EXPENSE",
            source_id=expense.expense_id,
            lines=lines,
            created_by=approved_by,
            commit=False,
        )

        # 7. Update status to APPROVED and link the resulting journal entry ID.
        expense.status = "APPROVED"
        expense.approved_by = approved_by
        expense.ledger_entry_id = journal.entry_id

        # Commit the transaction to persist updates and refresh model attributes.
        db.commit()
        db.refresh(expense)

        return expense

    except Exception:
        # Roll back on any validation or persistence failure to avoid orphan ledger entries.
        db.rollback()
        raise

def record_expense_payment(
    db: Session,
    *,
    expense_id: str,
    paid_by: str,
    paid_date,
    payment_mode: str,
    bank_account: str = "1001",
):
    """Pay an approved expense and clear its accounts payable balance in the general ledger."""

    try:
        # 1. Fetch the target expense record from the database.
        expense = db.get(Expense, expense_id)

        if expense is None:
            raise ValueError(f"Expense {expense_id} not found.")

        # 2. State machine check: ensure the bill is approved before disbursing funds.
        if expense.status != "APPROVED":
            raise ValueError(
                f"Cannot pay expense with status {expense.status}."
            )

        # 3. Guard against duplicate payments by inspecting the payment ledger link.
        if expense.payment_ledger_entry_id:
            raise ValueError("This expense already has a payment entry.")

        # Validate that a payment mode is specified.
        if not payment_mode or not payment_mode.strip():
            raise ValueError("Payment mode is required.")

        # Chronological integrity check: payment cannot precede the bill date.
        if paid_date < expense.expense_date:
            raise ValueError("Payment date cannot be before the expense date.")

        # 4. Construct balanced double-entry payment lines (Debit AP liability, Credit cash/bank asset).
        lines = [
            # Debit: Accounts Payable (2001) to extinguish the existing liability
            {
                "account_code": "2001",
                "debit": expense.total_amount,
                "credit": Decimal("0"),
                "cost_center_department_id": expense.department_id,
                "line_description": "Clear Accounts Payable",
            },
            # Credit: Bank or Cash Asset account to reflect the cash outflow
            {
                "account_code": bank_account,
                "debit": Decimal("0"),
                "credit": expense.total_amount,
                "cost_center_department_id": expense.department_id,
                "line_description": f"Vendor payment - {payment_mode}",
            },
        ]

        # 5. Create the journal entry without committing immediately (commit=False)
        # to ensure both the ledger post and expense update persist atomically.
        journal = create_journal_entry(
            db,
            entry_date=paid_date,
            posting_period=paid_date.strftime("%Y-%m"),
            financial_year=str(
                paid_date.year
                if paid_date.month >= 4
                else paid_date.year - 1
            ),
            description=f"Payment for expense {expense.bill_reference}",
            source_type="EXPENSE_PAYMENT",
            source_id=expense.expense_id,
            lines=lines,
            created_by=paid_by,
            commit=False,
        )

        # 6. Update the expense record status and link the payment journal reference.
        expense.status = "PAID"
        expense.paid_date = paid_date
        expense.payment_mode = payment_mode
        expense.payment_ledger_entry_id = journal.entry_id

        # Commit both updates together in a single transaction.
        db.commit()
        db.refresh(expense)

        return expense

    except Exception:
        # Roll back all changes if either ledger creation or bill update fails.
        db.rollback()
        raise

def get_vendor_monthly_spend(db: Session, year: int, month: int):
    """
    Return vendor-wise expense totals for a specific month.

    Includes approved and paid bills, excluding submitted bills.
    """
    from sqlalchemy import func, extract

    results = db.query(
        Vendor.vendor_id,
        Vendor.vendor_name,
        func.count(Expense.expense_id).label("bill_count"),
        func.sum(Expense.amount_excl_gst).label("total_expense"),
        func.sum(Expense.gst_amount).label("total_gst"),
        func.sum(Expense.total_amount).label("total_amount"),
    ).join(
        Expense,
        Expense.vendor_id == Vendor.vendor_id
    ).filter(
        extract("year", Expense.expense_date) == year,
        extract("month", Expense.expense_date) == month,
        Expense.status.in_(["APPROVED", "PAID"])
    ).group_by(
        Vendor.vendor_id,
        Vendor.vendor_name
    ).order_by(
        Vendor.vendor_name
    ).all()

    return [
        {
            "vendor_id": row.vendor_id,
            "vendor_name": row.vendor_name,
            "bill_count": row.bill_count,
            "total_expense": money(row.total_expense),
            "total_gst": money(row.total_gst),
            "total_amount": money(row.total_amount),
        }
        for row in results
    ]