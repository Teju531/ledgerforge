from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.services.ledger_service import reverse_journal_entry
from app.models import Base, ChartOfAccount
from app.services.ledger_service import (
    create_journal_entry,
    account_balance,
)


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        session.add_all([
            ChartOfAccount(
                account_code="5001",
                account_name="Salaries & Wages",
                account_type="EXPENSE",
                normal_balance="DEBIT",
                is_group="N",
                is_active="Y",
            ),
            ChartOfAccount(
                account_code="2100",
                account_name="Salaries Payable",
                account_type="LIABILITY",
                normal_balance="CREDIT",
                is_group="N",
                is_active="Y",
            ),
        ])
        session.commit()
        yield session

    engine.dispose()


def balanced_lines():
    return [
        {
            "account_code": "5001",
            "debit": Decimal("10000.00"),
            "credit": Decimal("0.00"),
            "line_description": "Salary expense",
        },
        {
            "account_code": "2100",
            "debit": Decimal("0.00"),
            "credit": Decimal("10000.00"),
            "line_description": "Salary payable",
        },
    ]


def test_create_balanced_journal_entry(db):
    entry = create_journal_entry(
        db,
        entry_date=date(2025, 4, 30),
        posting_period="2025-04",
        financial_year="2025-26",
        description="April payroll",
        source_type="PAYROLL_RUN",
        source_id="TEST-APRIL",
        lines=balanced_lines(),
    )
    assert entry.total_debit == entry.total_credit
    assert entry.status == "POSTED"


def test_reject_unbalanced_journal_entry(db):
    lines = balanced_lines()
    lines[1]["credit"] = Decimal("9000.00")

    with pytest.raises((ValueError, Exception)):
        create_journal_entry(
            db,
            entry_date=date(2025, 4, 30),
            posting_period="2025-04",
            financial_year="2025-26",
            description="Unbalanced entry",
            source_type="TEST",
            source_id="TEST-UNBALANCED",
            lines=lines,
        )


def test_account_balance_for_date(db):
    create_journal_entry(
        db,
        entry_date=date(2025, 4, 30),
        posting_period="2025-04",
        financial_year="2025-26",
        description="April payroll",
        source_type="TEST",
        source_id="TEST-BALANCE",
        lines=balanced_lines(),
    )

    balance = account_balance(db, "5001", date(2025, 4, 30))
    assert balance == Decimal("10000.00")

def test_reversal_swaps_debits_and_credits(db):
    original = create_journal_entry(
        db,
        entry_date=date(2025, 4, 30),
        posting_period="2025-04",
        financial_year="2025-26",
        description="April payroll",
        source_type="TEST",
        source_id="TEST-REVERSAL",
        lines=balanced_lines(),
    )

    reversal = reverse_journal_entry(
        db,
        original.entry_id,
        reversal_date=date(2025, 5, 1),
    )

    assert reversal.status == "POSTED"
    assert reversal.reversal_of_source_id == original.entry_id
    assert reversal.total_debit == original.total_credit
    assert reversal.total_credit == original.total_debit


def test_cannot_reverse_same_entry_twice(db):
    original = create_journal_entry(
        db,
        entry_date=date(2025, 4, 30),
        posting_period="2025-04",
        financial_year="2025-26",
        description="April payroll",
        source_type="TEST",
        source_id="TEST-DUPLICATE-REVERSAL",
        lines=balanced_lines(),
    )

    reverse_journal_entry(
        db,
        original.entry_id,
        reversal_date=date(2025, 5, 1),
    )

    with pytest.raises(ValueError, match="already been reversed"):
        reverse_journal_entry(
            db,
            original.entry_id,
            reversal_date=date(2025, 5, 2),
        )

def test_posted_entry_cannot_be_edited(db):
    entry = create_journal_entry(
        db,
        entry_date=date(2025, 4, 30),
        posting_period="2025-04",
        financial_year="2025-26",
        description="April payroll",
        source_type="TEST",
        source_id="TEST-READONLY",
        lines=balanced_lines(),
    )

    entry.description = "Changed posted entry"

    with pytest.raises(ValueError, match="read-only"):
        db.commit()

    db.rollback()

    db.refresh(entry)
    assert entry.description == "April payroll"