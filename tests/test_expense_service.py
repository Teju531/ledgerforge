# Standard testing, date, and numerical precision imports
import pytest
from datetime import date, datetime
from decimal import Decimal

# SQLAlchemy database engine, querying, and pooling tools
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

# Core declarative Base and individual domain models
from app.models.base import Base
from app.models import (
    Department,
    Role,
    Employee,
    Vendor,
    Expense,
    ChartOfAccount,
    JournalEntry,
    JournalLine,
)


@pytest.fixture
def expense_db():
    """Create an isolated, in-memory SQLite database populated with foundational test fixtures."""

    # Ensure all model tables are registered on Base.metadata before creation
    import app.models

    # Initialize an in-memory SQLite database sharing a single connection across threads
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # Generate all database tables defined on the shared declarative Base
    Base.metadata.create_all(engine)

    with Session(engine) as db:

        # 1. Create a parent department to act as an organizational cost center
        department = Department(
            department_id="D-TEST",
            department_name="Finance",
            cost_center="CC-TEST",
        )

        db.add(department)
        db.flush()

        # 2. Create a reference job role linked to the test department
        role = Role(
            role_id="R-TEST",
            department_id="D-TEST",
            role_title="Finance Officer",
            level=1,
            grade="G1",
            band_min_annual=300000,
            band_mid_annual=400000,
            band_max_annual=500000,
            overtime_eligible="N",
            band_year=2026,
        )

        db.add(role)
        db.flush()

        # 3. Create submitter and approver employees to test workflow authorization and segregation of duties
        employees = [
            Employee(
                employee_id="EMP-TEST-001",
                first_name="Test",
                last_name="Submitter",
                full_name="Test Submitter",
                work_email="submitter@test.com",
                gender="Other",
                date_of_birth=date(1995, 1, 1),
                hire_date=date(2025, 1, 1),
                employment_status="ACTIVE",
                employment_type="FULL_TIME",
                department_id="D-TEST",
                role_id="R-TEST",
                work_location="Mysuru",
                work_mode="OFFICE",
                highest_education="Bachelor's",
                prior_experience_years=1,
                career_gap_months=0,
                commute_distance_km=5,
                pf_applicable="Y",
                esi_applicable="N",
                notice_period_days=30,
                created_at=datetime.now(),
            ),
            Employee(
                employee_id="EMP-TEST-002",
                first_name="Test",
                last_name="Approver",
                full_name="Test Approver",
                work_email="approver@test.com",
                gender="Other",
                date_of_birth=date(1994, 1, 1),
                hire_date=date(2025, 1, 1),
                employment_status="ACTIVE",
                employment_type="FULL_TIME",
                department_id="D-TEST",
                role_id="R-TEST",
                work_location="Mysuru",
                work_mode="OFFICE",
                highest_education="Bachelor's",
                prior_experience_years=2,
                career_gap_months=0,
                commute_distance_km=5,
                pf_applicable="Y",
                esi_applicable="N",
                notice_period_days=30,
                created_at=datetime.now(),
            ),
        ]

        db.add_all(employees)

        # 4. Configure core general ledger chart of accounts (Expense, Asset, Liability, Bank)
        accounts = [
            # Base expense allocation account
            ChartOfAccount(
                account_code="5101",
                account_name="Office Rent",
                account_type="EXPENSE",
                normal_balance="DEBIT",
                is_group="N",
                is_active="Y",
            ),
            # Input tax asset account for recoverable GST
            ChartOfAccount(
                account_code="1200",
                account_name="GST Input Credit",
                account_type="ASSET",
                normal_balance="DEBIT",
                is_group="N",
                is_active="Y",
            ),
            # Accounts Payable liability account for outstanding vendor debt
            ChartOfAccount(
                account_code="2001",
                account_name="Accounts Payable",
                account_type="LIABILITY",
                normal_balance="CREDIT",
                is_group="N",
                is_active="Y",
            ),
            # Operating cash/bank asset account used for invoice disbursement
            ChartOfAccount(
                account_code="1001",
                account_name="Bank",
                account_type="ASSET",
                normal_balance="DEBIT",
                is_group="N",
                is_active="Y",
            ),
        ]

        db.add_all(accounts)
        db.flush()

        # 5. Create an active vendor record linked to the default rent expense account
        vendor = Vendor(
            vendor_id="V-TEST-001",
            vendor_name="Test Vendor",
            primary_expense_account="5101",
            payment_terms_days=30,
            city="Mysuru",
            is_active=True,
        )

        db.add(vendor)
        db.commit()

        # Provide the initialized database session to the consuming test function
        yield db

    # Teardown: Drop all schema artifacts and terminate database connection pool
    Base.metadata.drop_all(engine)
    engine.dispose()


# Import date and Decimal types for test fixtures and assertions
from datetime import date
from decimal import Decimal

# Import the service function under test
from app.services.expense_service import submit_expense


def test_submit_expense_creates_submitted_bill(expense_db):
    """Verify that a valid vendor bill is submitted successfully with correct initial state."""

    # Invoke service to create and persist a new expense bill
    expense = submit_expense(
        expense_db,
        expense_id="EXP-TEST-001",
        expense_date=date(2026, 11, 1),
        category_account="5101",
        vendor_id="V-TEST-001",
        bill_reference="BILL-TEST-001",
        description="Office rent",
        department_id="D-TEST",
        amount_excl_gst=Decimal("10000"),
        gst_rate_percent=Decimal("18"),
        gst_amount=Decimal("1800"),
        total_amount=Decimal("11800"),
        due_date=date(2026, 12, 1),
        submitted_by="EMP-TEST-001",
    )

    # Assert primary key and basic metadata match input
    assert expense.expense_id == "EXP-TEST-001"
    # Assert workflow state initializes to SUBMITTED
    assert expense.status == "SUBMITTED"
    # Assert audit trail links to the submitting employee
    assert expense.submitted_by == "EMP-TEST-001"
    # Assert no general ledger entry is posted prior to approval
    assert expense.ledger_entry_id is None

def test_duplicate_vendor_bill_is_rejected(expense_db):
    """Verify that the same vendor cannot submit the same bill reference twice."""
    # Local import of the expense submission service
    from app.services.expense_service import submit_expense

    # Base payload representing a valid vendor invoice submission
    bill_data = {
        "expense_id": "EXP-TEST-002",
        "expense_date": date(2026, 11, 1),
        "category_account": "5101",
        "vendor_id": "V-TEST-001",
        "bill_reference": "BILL-DUPLICATE-001",
        "description": "Office rent",
        "department_id": "D-TEST",
        "amount_excl_gst": Decimal("10000"),
        "gst_rate_percent": Decimal("18"),
        "gst_amount": Decimal("1800"),
        "total_amount": Decimal("11800"),
        "due_date": date(2026, 12, 1),
        "submitted_by": "EMP-TEST-001",
    }

    # Initial submission of the vendor bill succeeds
    submit_expense(expense_db, **bill_data)

    # Change the primary key while keeping the vendor_id and bill_reference identical
    bill_data["expense_id"] = "EXP-TEST-003"

    # Verify that attempting to submit an existing bill reference for the same vendor raises a ValueError
    with pytest.raises(ValueError, match="already exists"):
        submit_expense(expense_db, **bill_data)

def test_inactive_vendor_cannot_submit_expense(expense_db):
    """Verify that submitting an expense bill against a deactivated vendor is rejected."""
    # Local import of the expense submission service
    from app.services.expense_service import submit_expense

    # Retrieve existing test vendor and set status to inactive
    vendor = expense_db.get(Vendor, "V-TEST-001")
    vendor.is_active = False
    expense_db.commit()

    # Verify that attempting to bill an inactive vendor raises a ValueError
    with pytest.raises(ValueError, match="inactive"):
        submit_expense(
            expense_db,
            expense_id="EXP-TEST-004",
            expense_date=date(2026, 11, 1),
            category_account="5101",
            vendor_id="V-TEST-001",
            bill_reference="BILL-INACTIVE-001",
            description="Office rent",
            department_id="D-TEST",
            amount_excl_gst=Decimal("10000"),
            gst_rate_percent=Decimal("18"),
            gst_amount=Decimal("1800"),
            total_amount=Decimal("11800"),
            due_date=date(2026, 12, 1),
            submitted_by="EMP-TEST-001",
        )

def test_invalid_gst_amount_is_rejected(expense_db):
    """Verify that submitting an expense with a mismatched GST amount is rejected."""
    # Local import of the expense submission service
    from app.services.expense_service import submit_expense

    # Expect a ValueError due to arithmetic mismatch between subtotal * rate and declared GST amount
    with pytest.raises(ValueError):
        submit_expense(
            expense_db,
            expense_id="EXP-TEST-005",
            expense_date=date(2026, 11, 1),
            category_account="5101",
            vendor_id="V-TEST-001",
            bill_reference="BILL-GST-001",
            description="Office rent",
            department_id="D-TEST",
            amount_excl_gst=Decimal("10000"),
            gst_rate_percent=Decimal("18"),
            gst_amount=Decimal("1500"),  # Incorrect: should be 1800 (10000 * 18%)
            total_amount=Decimal("11500"),
            due_date=date(2026, 12, 1),
            submitted_by="EMP-TEST-001",
        )

def test_submitter_cannot_approve_own_expense(expense_db):
    """Verify segregation of duties: employees cannot approve their own expense submissions."""
    # Local imports for submission and approval services
    from app.services.expense_service import submit_expense, approve_expense

    # Submit an initial bill created by EMP-TEST-001
    submit_expense(
        expense_db,
        expense_id="EXP-TEST-006",
        expense_date=date(2026, 11, 1),
        category_account="5101",
        vendor_id="V-TEST-001",
        bill_reference="BILL-SELF-001",
        description="Office rent",
        department_id="D-TEST",
        amount_excl_gst=Decimal("10000"),
        gst_rate_percent=Decimal("18"),
        gst_amount=Decimal("1800"),
        total_amount=Decimal("11800"),
        due_date=date(2026, 12, 1),
        submitted_by="EMP-TEST-001",
    )

    # Verify that approving with the same employee ID (EMP-TEST-001) raises a self-approval ValueError
    with pytest.raises(ValueError, match="cannot approve"):
        approve_expense(
            expense_db,
            expense_id="EXP-TEST-006",
            approved_by="EMP-TEST-001",
        )

def test_expense_approval_creates_balanced_journal_entry(expense_db):
    """Verify that approving an expense generates a balanced double-entry journal transaction."""
    # Local imports for submission and approval services
    from app.services.expense_service import submit_expense, approve_expense

    # Submit an initial bill created by EMP-TEST-001
    submit_expense(
        expense_db,
        expense_id="EXP-TEST-007",
        expense_date=date(2026, 11, 1),
        category_account="5101",
        vendor_id="V-TEST-001",
        bill_reference="BILL-APPROVE-001",
        description="Office rent",
        department_id="D-TEST",
        amount_excl_gst=Decimal("10000"),
        gst_rate_percent=Decimal("18"),
        gst_amount=Decimal("1800"),
        total_amount=Decimal("11800"),
        due_date=date(2026, 12, 1),
        submitted_by="EMP-TEST-001",
    )

    # Approve using a different authorized employee (EMP-TEST-002)
    expense = approve_expense(
        expense_db,
        expense_id="EXP-TEST-007",
        approved_by="EMP-TEST-002",
    )

    # Verify status transition, approver attribution, and ledger linkage
    assert expense.status == "APPROVED"
    assert expense.approved_by == "EMP-TEST-002"
    assert expense.ledger_entry_id is not None

    # Fetch the generated journal entry header from the database
    journal_entry = expense_db.get(
        JournalEntry, expense.ledger_entry_id
    )

    assert journal_entry is not None

    # Query all journal line items associated with the generated entry
    lines = expense_db.scalars(
        select(JournalLine).where(
            JournalLine.entry_id == expense.ledger_entry_id
        )
    ).all()

    # Aggregate debit and credit line totals
    total_debit = sum(line.debit for line in lines)
    total_credit = sum(line.credit for line in lines)

    # Confirm matching debits and credits satisfy standard double-entry balancing rules
    assert total_debit == Decimal("11800.00")
    assert total_credit == Decimal("11800.00")
    assert total_debit == total_credit

def test_payment_before_approval_is_rejected(expense_db):
    """Verify that attempting to pay a bill in SUBMITTED status before approval is rejected."""
    # Local imports for bill submission and payment processing services
    from app.services.expense_service import (
        submit_expense,
        record_expense_payment,
    )

    # Submit an initial bill (status defaults to SUBMITTED)
    submit_expense(
        expense_db,
        expense_id="EXP-TEST-008",
        expense_date=date(2026, 11, 1),
        category_account="5101",
        vendor_id="V-TEST-001",
        bill_reference="BILL-PAYMENT-001",
        description="Office rent",
        department_id="D-TEST",
        amount_excl_gst=Decimal("10000"),
        gst_rate_percent=Decimal("18"),
        gst_amount=Decimal("1800"),
        total_amount=Decimal("11800"),
        due_date=date(2026, 12, 1),
        submitted_by="EMP-TEST-001",
    )

    # Verify that recording payment directly on an unapproved bill raises a ValueError
    with pytest.raises(ValueError):
        record_expense_payment(
            expense_db,
            expense_id="EXP-TEST-008",
            paid_by="EMP-TEST-002",
            paid_date=date(2026, 11, 2),
            payment_mode="BANK_TRANSFER",
        )

def test_approved_expense_can_be_paid(expense_db):
    """Verify that an approved expense bill can be settled and posts a balanced payment journal entry."""
    # Local imports for bill submission, approval, and payment processing services
    from app.services.expense_service import (
        submit_expense,
        approve_expense,
        record_expense_payment,
    )

    # 1. Submit an initial expense bill created by EMP-TEST-001
    submit_expense(
        expense_db,
        expense_id="EXP-TEST-009",
        expense_date=date(2026, 11, 1),
        category_account="5101",
        vendor_id="V-TEST-001",
        bill_reference="BILL-PAYMENT-002",
        description="Office rent",
        department_id="D-TEST",
        amount_excl_gst=Decimal("10000"),
        gst_rate_percent=Decimal("18"),
        gst_amount=Decimal("1800"),
        total_amount=Decimal("11800"),
        due_date=date(2026, 12, 1),
        submitted_by="EMP-TEST-001",
    )

    # 2. Transition bill status to APPROVED by manager EMP-TEST-002
    approve_expense(
        expense_db,
        expense_id="EXP-TEST-009",
        approved_by="EMP-TEST-002",
    )

    # 3. Disburse payment against the approved invoice
    expense = record_expense_payment(
        expense_db,
        expense_id="EXP-TEST-009",
        paid_by="EMP-TEST-002",
        paid_date=date(2026, 11, 2),
        payment_mode="BANK_TRANSFER",
    )

    # Verify status transition and payment audit metadata on the expense record
    assert expense.status == "PAID"
    assert expense.paid_date == date(2026, 11, 2)
    assert expense.payment_mode == "BANK_TRANSFER"
    assert expense.payment_ledger_entry_id is not None

    # Query lines from the linked payment journal entry
    lines = expense_db.scalars(
        select(JournalLine).where(
            JournalLine.entry_id == expense.payment_ledger_entry_id
        )
    ).all()

    # Confirm exactly two lines: Debit AP liability (2001) and Credit Bank asset (1001)
    assert len(lines) == 2

    # Aggregate debit and credit line totals
    total_debit = sum(line.debit for line in lines)
    total_credit = sum(line.credit for line in lines)

    # Confirm the payment entry is balanced and matches the total invoice amount
    assert total_debit == Decimal("11800.00")
    assert total_credit == Decimal("11800.00")

def test_payment_does_not_record_expense_twice(expense_db):
    """Verify that settling a bill clears accounts payable without duplicating expense debits."""
    # Local imports for bill lifecycle services
    from app.services.expense_service import (
        submit_expense,
        approve_expense,
        record_expense_payment,
    )

    # 1. Submit the initial vendor bill
    submit_expense(
        expense_db,
        expense_id="EXP-TEST-010",
        expense_date=date(2026, 11, 1),
        category_account="5101",
        vendor_id="V-TEST-001",
        bill_reference="BILL-DOUBLE-001",
        description="Office rent",
        department_id="D-TEST",
        amount_excl_gst=Decimal("10000"),
        gst_rate_percent=Decimal("18"),
        gst_amount=Decimal("1800"),
        total_amount=Decimal("11800"),
        due_date=date(2026, 12, 1),
        submitted_by="EMP-TEST-001",
    )

    # 2. Approve bill to post initial accrual journal entry (Debit 5101, Credit 2001)
    approved = approve_expense(
        expense_db,
        expense_id="EXP-TEST-010",
        approved_by="EMP-TEST-002",
    )

    approval_entry_id = approved.ledger_entry_id

    # 3. Disburse invoice payment (Debit 2001, Credit 1001)
    record_expense_payment(
        expense_db,
        expense_id="EXP-TEST-010",
        paid_by="EMP-TEST-002",
        paid_date=date(2026, 11, 2),
        payment_mode="BANK_TRANSFER",
    )

    # Check that the payment entry does not touch or re-debit the primary expense account (5101)
    payment_lines = expense_db.scalars(
        select(JournalLine).where(
            JournalLine.entry_id == approved.payment_ledger_entry_id
        )
    ).all()

    assert all(line.account_code != "5101" for line in payment_lines)

    # Verify that the original accrual entry remains intact and correctly recognized the base expense
    approval_lines = expense_db.scalars(
        select(JournalLine).where(
            JournalLine.entry_id == approval_entry_id
        )
    ).all()

    expense_debit = sum(
        line.debit
        for line in approval_lines
        if line.account_code == "5101"
    )

    assert expense_debit == Decimal("10000.00")

def test_expense_cannot_be_paid_twice(expense_db):
    """Verify that attempting to pay an already settled bill raises a validation error."""
    # Local imports for bill submission, approval, and payment processing services
    from app.services.expense_service import (
        submit_expense,
        approve_expense,
        record_expense_payment,
    )

    # 1. Submit an initial expense bill created by EMP-TEST-001
    submit_expense(
        expense_db,
        expense_id="EXP-TEST-011",
        expense_date=date(2026, 11, 1),
        category_account="5101",
        vendor_id="V-TEST-001",
        bill_reference="BILL-DOUBLE-PAY-001",
        description="Office rent",
        department_id="D-TEST",
        amount_excl_gst=Decimal("10000"),
        gst_rate_percent=Decimal("18"),
        gst_amount=Decimal("1800"),
        total_amount=Decimal("11800"),
        due_date=date(2026, 12, 1),
        submitted_by="EMP-TEST-001",
    )

    # 2. Approve bill to post initial accrual journal entry and set status to APPROVED
    approve_expense(
        expense_db,
        expense_id="EXP-TEST-011",
        approved_by="EMP-TEST-002",
    )

    # 3. Disburse initial payment, transitioning bill status to PAID
    record_expense_payment(
        expense_db,
        expense_id="EXP-TEST-011",
        paid_by="EMP-TEST-002",
        paid_date=date(2026, 11, 2),
        payment_mode="BANK_TRANSFER",
    )

    # 4. Verify that attempting a second payment against the same bill is rejected
    with pytest.raises(ValueError):
        record_expense_payment(
            expense_db,
            expense_id="EXP-TEST-011",
            paid_by="EMP-TEST-002",
            paid_date=date(2026, 11, 3),
            payment_mode="BANK_TRANSFER",
        )

def test_vendor_monthly_spend_report(expense_db):
    """Verify that vendor monthly spend aggregation accurately calculates totals for approved bills."""
    # Local imports for bill submission, approval, and report generation services
    from app.services.expense_service import (
        submit_expense,
        approve_expense,
        get_vendor_monthly_spend,
    )

    # 1. Submit an initial bill for November 2026
    submit_expense(
        expense_db,
        expense_id="EXP-TEST-012",
        expense_date=date(2026, 11, 5),
        category_account="5101",
        vendor_id="V-TEST-001",
        bill_reference="BILL-REPORT-001",
        description="Office rent",
        department_id="D-TEST",
        amount_excl_gst=Decimal("10000"),
        gst_rate_percent=Decimal("18"),
        gst_amount=Decimal("1800"),
        total_amount=Decimal("11800"),
        due_date=date(2026, 12, 5),
        submitted_by="EMP-TEST-001",
    )

    # 2. Approve the bill so it qualifies for monthly spend aggregation (APPROVED status)
    approve_expense(
        expense_db,
        expense_id="EXP-TEST-012",
        approved_by="EMP-TEST-002",
    )

    # 3. Query the aggregated monthly vendor spend report for November 2026
    report = get_vendor_monthly_spend(
        expense_db,
        year=2026,
        month=11,
    )

    # Assert exactly one vendor row is returned
    assert len(report) == 1

    vendor_report = report[0]

    # Verify vendor identity, bill count, and financial aggregations match the approved invoice
    assert vendor_report["vendor_id"] == "V-TEST-001"
    assert vendor_report["bill_count"] == 1
    assert vendor_report["total_expense"] == Decimal("10000.00")
    assert vendor_report["total_gst"] == Decimal("1800.00")
    assert vendor_report["total_amount"] == Decimal("11800.00")