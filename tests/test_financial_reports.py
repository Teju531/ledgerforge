# Standard library imports for date representation and exact decimal arithmetic
from datetime import date
from decimal import Decimal

# Testing framework and SQLAlchemy in-memory engine constructs
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

# Application models and double-entry general ledger service
from app.models import Base, ChartOfAccount
from app.services.ledger_service import create_journal_entry
# Financial report generator services under test
from app.services.financial_reports_service import (
    get_trial_balance,
    get_profit_loss,
    get_balance_sheet,
)


@pytest.fixture
def db():
    """
    Provide an isolated in-memory SQLite database initialized with core Chart of Accounts.

    Uses StaticPool to preserve session state across the test lifecycle.
    Seeds fundamental Asset, Equity, Income, Expense, and Contra-Asset accounts.
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    with Session(engine) as session:
        session.add_all([
            # Asset Account (Debit normal)
            ChartOfAccount(
                account_code="1001",
                account_name="Cash",
                account_type="ASSET",
                normal_balance="DEBIT",
                is_group="N",
                is_active="Y",
            ),
            # Equity Account (Credit normal)
            ChartOfAccount(
                account_code="3001",
                account_name="Share Capital",
                account_type="EQUITY",
                normal_balance="CREDIT",
                is_group="N",
                is_active="Y",
            ),
            # Income Account (Credit normal)
            ChartOfAccount(
                account_code="4001",
                account_name="Service Revenue",
                account_type="INCOME",
                normal_balance="CREDIT",
                is_group="N",
                is_active="Y",
            ),
            # Expense Account (Debit normal)
            ChartOfAccount(
                account_code="5001",
                account_name="Salary Expense",
                account_type="EXPENSE",
                normal_balance="DEBIT",
                is_group="N",
                is_active="Y",
            ),
            # Contra-Asset Account (Credit normal)
            ChartOfAccount(
                account_code="1590",
                account_name="Accumulated Depreciation",
                account_type="ASSET",
                normal_balance="CREDIT",
                is_group="N",
                is_active="Y",
            ),
        ])

        session.commit()
        yield session

    engine.dispose()


def create_test_entry(db, entry_date, description, source_id, lines):
    """Convenience helper to record posted double-entry journal entries for test scenarios."""
    return create_journal_entry(
        db,
        entry_date=entry_date,
        posting_period="2025-04",
        financial_year="2025-26",
        description=description,
        source_type="TEST",
        source_id=source_id,
        lines=lines,
    )


@pytest.fixture
def sample_transactions(db):
    """
    Seed a representative sequence of posted journal transactions:
    1. Capital injection (+100,000 Cash, +100,000 Share Capital)
    2. Revenue received (+50,000 Cash, +50,000 Revenue)
    3. Expense paid (-20,000 Cash, +20,000 Salary Expense)
    4. Depreciation recorded (+10,000 Expense, +10,000 Accumulated Depreciation)
    """
    # Share capital introduced: 100,000
    create_test_entry(
        db,
        date(2025, 4, 1),
        "Capital introduced",
        "TEST-CAPITAL",
        [
            {
                "account_code": "1001",
                "debit": Decimal("100000.00"),
                "credit": Decimal("0.00"),
            },
            {
                "account_code": "3001",
                "debit": Decimal("0.00"),
                "credit": Decimal("100000.00"),
            },
        ],
    )

    # Revenue earned: 50,000
    create_test_entry(
        db,
        date(2025, 4, 15),
        "Service revenue",
        "TEST-REVENUE",
        [
            {
                "account_code": "1001",
                "debit": Decimal("50000.00"),
                "credit": Decimal("0.00"),
            },
            {
                "account_code": "4001",
                "debit": Decimal("0.00"),
                "credit": Decimal("50000.00"),
            },
        ],
    )

    # Salary expense paid: 20,000
    create_test_entry(
        db,
        date(2025, 4, 30),
        "Salary expense",
        "TEST-SALARY",
        [
            {
                "account_code": "5001",
                "debit": Decimal("20000.00"),
                "credit": Decimal("0.00"),
            },
            {
                "account_code": "1001",
                "debit": Decimal("0.00"),
                "credit": Decimal("20000.00"),
            },
        ],
    )

    # Accumulated depreciation: 10,000
    create_test_entry(
        db,
        date(2025, 4, 30),
        "Accumulated depreciation",
        "TEST-DEPRECIATION",
        [
            {
                "account_code": "5001",
                "debit": Decimal("10000.00"),
                "credit": Decimal("0.00"),
            },
            {
                "account_code": "1590",
                "debit": Decimal("0.00"),
                "credit": Decimal("10000.00"),
            },
        ],
    )


def test_trial_balance_report(db, sample_transactions):
    """
    Verify that the Trial Balance report correctly compiles all accounts,
    confirms equal gross debits and credits, and reflects zero imbalance difference.
    """
    report = get_trial_balance(
        db,
        date(2025, 4, 1),
        date(2025, 4, 30),
    )

    # Assert cumulative debit and credit balance equality (180,000 gross)
    assert report["total_debit"] == Decimal("180000.00")
    assert report["total_credit"] == Decimal("180000.00")
    assert report["difference"] == Decimal("0.00")

    # Assert that all active postable accounts are represented
    assert len(report["accounts"]) == 5


def test_profit_loss_report(db, sample_transactions):
    """
    Verify that the Profit & Loss report computes net operating profit
    by deducting cumulative operating expenses from earned revenues.
    """
    report = get_profit_loss(
        db,
        date(2025, 4, 1),
        date(2025, 4, 30),
    )

    # Assert revenue, expense, and net profit calculations (50,000 - 30,000 = 20,000)
    assert report["total_income"] == Decimal("50000.00")
    assert report["total_expenses"] == Decimal("30000.00")
    assert report["net_profit"] == Decimal("20000.00")


def test_balance_sheet_report(db, sample_transactions):
    """
    Verify that the Balance Sheet report accounts for Assets, Liabilities, Equity,
    incorporates net profit from operations, and properly reflects contra-asset accounts.
    """
    report = get_balance_sheet(
        db,
        date(2025, 4, 30),
    )

    # Assert basic accounting equation components: Assets (130,000) = Equity (100,000) + Net Profit (20,000) + Liabilities (0)
    assert report["total_assets"] == Decimal("120000.00")
    assert report["total_liabilities"] == Decimal("0.00")
    assert report["total_equity"] == Decimal("100000.00")
    assert report["current_profit"] == Decimal("20000.00")

    # Assert net balance sheet balancing difference is exactly zero
    assert report["balance_difference"] == Decimal("0.00")

    # Verify that credit-normal contra-asset account reduces overall asset valuation with a negative balance
    depreciation = next(
        account
        for account in report["assets"]
        if account["account_code"] == "1590"
    )

    assert depreciation["balance"] == Decimal("-10000.00")