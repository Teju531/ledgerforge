# Standard library imports for temporal operations and exact decimal representations
from datetime import date
from decimal import Decimal

# Testing framework and SQLAlchemy primitives
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

# Local domain models and services under test
from app.models import Base, ChartOfAccount
from app.models.payroll import PayrollRun, PayrollItem
from app.models.journal_entry import JournalEntry
from app.services.payroll_lifecycle_service import approve_payroll_run
from app.services import payroll_lifecycle_service
from app.services.payroll_lifecycle_service import (
    approve_payroll_run,
    process_payroll_run,
    mark_payroll_paid,
    reverse_payroll_run,
)


@pytest.fixture
def db():
    """
    In-memory SQLite fixture initialized with standard Chart of Accounts
    and a sample processed payroll batch with a single line-item payslip.
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # Provision all database tables defined on Declarative Base
    Base.metadata.create_all(engine)

    # Standard Chart of Accounts seed for payroll accruals (Expenses & Liabilities)
    accounts = [
        ("5001", "Salaries & Wages", "EXPENSE", "DEBIT"),
        ("5002", "Overtime Expense", "EXPENSE", "DEBIT"),
        ("5003", "Incentives & Bonus", "EXPENSE", "DEBIT"),
        ("5004", "Employer PF Contribution", "EXPENSE", "DEBIT"),
        ("5005", "Employer ESI Contribution", "EXPENSE", "DEBIT"),
        ("2100", "Salaries Payable", "LIABILITY", "CREDIT"),
        ("2110", "PF Payable", "LIABILITY", "CREDIT"),
        ("2120", "ESI Payable", "LIABILITY", "CREDIT"),
        ("2130", "TDS on Salary Payable", "LIABILITY", "CREDIT"),
        ("2140", "Professional Tax Payable", "LIABILITY", "CREDIT"),
    ]

    with Session(engine) as session:
        # Seed Chart of Accounts
        session.add_all([
            ChartOfAccount(
                account_code=code,
                account_name=name,
                account_type=account_type,
                normal_balance=normal_balance,
                is_group="N",
                is_active="Y",
            )
            for code, name, account_type, normal_balance in accounts
        ])

        # Seed pre-processed parent PayrollRun batch
        session.add(
            PayrollRun(
                run_id="TEST-PAYROLL-001",
                period_start=date(2026, 10, 1),
                period_end=date(2026, 10, 31),
                status="PROCESSED",
                employees_paid=1,
                total_gross=Decimal("10000.00"),
                total_deductions=Decimal("2200.00"),
                total_net=Decimal("7800.00"),
                total_employer_contributions=Decimal("1200.00"),
                total_employer_cost=Decimal("11200.00"),
            )
        )

        # Seed itemized payslip matching the parent batch totals
        session.add(
            PayrollItem(
                run_id="TEST-PAYROLL-001",
                employee_id="EMP-TEST-001",
                gross_pay=Decimal("10000.00"),
                earned_fixed_pay=Decimal("10000.00"),
                overtime_pay=Decimal("0.00"),
                variable_pay=Decimal("0.00"),
                pf_employee=Decimal("1200.00"),
                esi_employee=Decimal("0.00"),
                professional_tax=Decimal("0.00"),
                tds=Decimal("1000.00"),
                other_deductions=Decimal("0.00"),
                total_deductions=Decimal("2200.00"),
                net_pay=Decimal("7800.00"),
                pf_employer=Decimal("1200.00"),
                esi_employer=Decimal("0.00"),
                employer_cost=Decimal("11200.00"),
            )
        )

        session.commit()
        yield session

    engine.dispose()


def test_approve_processed_payroll(db):
    """Verify that approving a processed payroll batch transitions status and posts a balanced journal entry."""

    # Approve the prepared payroll run
    run = approve_payroll_run(
        db,
        "TEST-PAYROLL-001",
        "TEST_USER",
    )

    # Assert batch-level audit and lifecycle updates
    assert run.status == "APPROVED"
    assert run.journal_entry_id is not None
    assert run.approved_by == "TEST_USER"

    # Fetch the linked ledger journal entry header
    journal = db.execute(
        select(JournalEntry).where(
            JournalEntry.entry_id == run.journal_entry_id
        )
    ).scalar_one()

    # Confirm general ledger metadata and balancing: Total Cost to Company = 11,200.00
    assert journal.status == "POSTED"
    assert journal.source_type == "PAYROLL_RUN"
    assert journal.source_id == "TEST-PAYROLL-001"
    assert journal.total_debit == Decimal("11200.00")
    assert journal.total_credit == Decimal("11200.00")


def test_approval_is_idempotent(db):
    """Verify that repeated approval invocations return the existing record without duplicating journal entries."""

    # Initial approval posting
    first = approve_payroll_run(
        db,
        "TEST-PAYROLL-001",
        "TEST_USER",
    )

    first_journal_id = first.journal_entry_id

    # Secondary approval invocation on the same batch
    second = approve_payroll_run(
        db,
        "TEST-PAYROLL-001",
        "TEST_USER",
    )

    # Confirm status stability and ledger entry reuse
    assert second.status == "APPROVED"
    assert second.journal_entry_id == first_journal_id

    # Query all journal entries associated with this payroll run
    journals = db.execute(
        select(JournalEntry).where(
            JournalEntry.source_type == "PAYROLL_RUN",
            JournalEntry.source_id == "TEST-PAYROLL-001",
        )
    ).scalars().all()

    # Assert strict single-entry constraint
    assert len(journals) == 1


def test_failed_approval_rolls_back(db):
    """Verify that downstream ledger validation failures roll back all modifications cleanly."""

    # Trigger a posting failure by deleting an essential expense account (5001)
    account = db.get(ChartOfAccount, "5001")
    db.delete(account)
    db.commit()

    # Approval attempt should raise an exception during journal creation
    with pytest.raises(Exception):
        approve_payroll_run(
            db,
            "TEST-PAYROLL-001",
            "TEST_USER",
        )

    # Refresh session cache to inspect underlying database persistence state
    db.expire_all()

    run = db.get(PayrollRun, "TEST-PAYROLL-001")

    # Assert payroll run remains in PROCESSED status with no linked journal entry or approval timestamp
    assert run.status == "PROCESSED"
    assert run.journal_entry_id is None
    assert run.approved_at is None

    # Assert no orphaned journal entries were persisted
    journals = db.execute(
        select(JournalEntry).where(
            JournalEntry.source_id == "TEST-PAYROLL-001"
        )
    ).scalars().all()

    assert len(journals) == 0

def test_process_draft_payroll(db, monkeypatch):
    """Verify that a DRAFT payroll batch transitions to PROCESSED and persists calculated items."""

    # Seed a payroll batch in DRAFT status
    run = PayrollRun(
        run_id="TEST-PROCESS-001",
        period_start=date(2026, 10, 1),
        period_end=date(2026, 10, 31),
        status="DRAFT",
    )
    db.add(run)
    db.commit()

    # Mock structured input row assembled from attendance and salary structures
    fake_input = [{
        "employee_id": "EMP-TEST-002",
        "overtime_eligible": False,
    }]

    # Mock calculated payslip matching calculator domain output format
    fake_result = {
        "run_id": "TEST-PROCESS-001",
        "employee_id": "EMP-TEST-002",
        "gross_pay": Decimal("10000.00"),
        "earned_fixed_pay": Decimal("10000.00"),
        "overtime_pay": Decimal("0.00"),
        "variable_pay": Decimal("0.00"),
        "pf_employee": Decimal("1200.00"),
        "esi_employee": Decimal("0.00"),
        "professional_tax": Decimal("0.00"),
        "tds": Decimal("1000.00"),
        "other_deductions": Decimal("0.00"),
        "total_deductions": Decimal("2200.00"),
        "net_pay": Decimal("7800.00"),
        "pf_employer": Decimal("1200.00"),
        "esi_employer": Decimal("0.00"),
        "employer_cost": Decimal("11200.00"),
    }

    # Patch input assembly and calculation dependencies to isolate lifecycle processing logic
    monkeypatch.setattr(
        payroll_lifecycle_service,
        "get_overtime_eligible_employee_ids",
        lambda *args: set(),
    )
    monkeypatch.setattr(
        payroll_lifecycle_service,
        "build_monthly_payroll_inputs",
        lambda **kwargs: fake_input,
    )
    monkeypatch.setattr(
        payroll_lifecycle_service,
        "load_payroll_tax_configuration",
        lambda **kwargs: ([], {}),
    )
    monkeypatch.setattr(
        payroll_lifecycle_service,
        "load_statutory_configuration",
        lambda **kwargs: {
            "PF": {
                "employee_rate": Decimal("12"),
                "employer_rate": Decimal("12"),
                "wage_ceiling": Decimal("15000"),
                "wage_limit": None,
            },
            "ESI": {
                "employee_rate": Decimal("0.75"),
                "employer_rate": Decimal("3.25"),
                "wage_ceiling": None,
                "wage_limit": Decimal("21000"),
            },
        },
    )
    monkeypatch.setattr(
        payroll_lifecycle_service,
        "load_payroll_parameters_configuration",
        lambda **kwargs: {
            "PT_MONTHLY": Decimal("200"),
            "PT_GROSS_THRESHOLD": Decimal("25000"),
            "OT_MULTIPLIER": Decimal("2"),
            "OT_MONTHLY_CAP_HOURS": Decimal("50"),
            "WORKING_HOURS_PER_MONTH": Decimal("208"),
        },
    )
    monkeypatch.setattr(
        payroll_lifecycle_service,
        "calculate_employee_month",
        lambda **kwargs: fake_result,
    )

    # Execute payroll batch calculation and persistence
    result = process_payroll_run(db, "TEST-PROCESS-001")

    # Assert lifecycle advancement and aggregated header totals
    assert result.status == "PROCESSED"
    assert result.employees_paid == 1
    assert result.total_net == Decimal("7800.00")

    # Assert that the payslip record was committed to the database
    items = db.query(PayrollItem).filter_by(
        run_id="TEST-PROCESS-001"
    ).all()

    assert len(items) == 1


def test_process_payroll_is_idempotent(db, monkeypatch):
    """Verify that attempting to process an already PROCESSED run returns cleanly without duplicating items."""

    # Retrieve pre-processed run seeded by fixture
    run = db.get(PayrollRun, "TEST-PAYROLL-001")

    # Process again; idempotency guard should return early
    result = process_payroll_run(db, run.run_id)

    assert result.status == "PROCESSED"

    # Confirm item count remains exactly 1 and was not re-inserted
    items = db.query(PayrollItem).filter_by(
        run_id=run.run_id
    ).count()

    assert items == 1

def test_mark_payroll_paid(db):
    """Only approved payroll can be marked paid."""

    approve_payroll_run(db, "TEST-PAYROLL-001", "TEST_USER")

    run = mark_payroll_paid(
        db,
        "TEST-PAYROLL-001",
        date(2026, 11, 5),
    )

    assert run.status == "PAID"
    assert run.pay_date == date(2026, 11, 5)
    assert run.paid_at is not None

    # Repeated payment marking must not change the result.
    second = mark_payroll_paid(db, "TEST-PAYROLL-001")

    assert second.status == "PAID"


def test_reverse_payroll_run(db):
    """Reversal must create one opposite journal entry."""

    approved = approve_payroll_run(
        db, "TEST-PAYROLL-001", "TEST_USER"
    )
    original_id = approved.journal_entry_id

    run = reverse_payroll_run(
        db,
        "TEST-PAYROLL-001",
        date(2026, 11, 6),
        "TEST_USER",
    )

    assert run.status == "REVERSED"

    reversals = db.query(JournalEntry).filter_by(
        reversal_of_source_id=original_id
    ).all()

    assert len(reversals) == 1
    assert reversals[0].status == "POSTED"
    assert reversals[0].total_debit == Decimal("11200.00")
    assert reversals[0].total_credit == Decimal("11200.00")

    # A second reversal must be rejected.
    with pytest.raises(ValueError):
        reverse_payroll_run(
            db,
            "TEST-PAYROLL-001",
            date(2026, 11, 7),
            "TEST_USER",
        )

    assert db.query(JournalEntry).filter_by(
        reversal_of_source_id=original_id
    ).count() == 1