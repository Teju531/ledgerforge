"""THIS FILE IS USED FOR MANAGING GENERAL LEDGER TRANSACTIONS IN THE ACCOUNTING SYSTEM.
IT PROVIDES FUNCTIONS TO CREATE, REVERSE, AND QUERY JOURNAL ENTRIES AND LINES"""
from datetime import date
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.chart_of_account import ChartOfAccount
from app.models.journal_entry import JournalEntry
from app.models.journal_line import JournalLine
import app.services.ledger_protection  # Register posted-entry protection


def create_journal_entry(
    db: Session,
    *,
    entry_date: date,
    posting_period: str,
    financial_year: str,
    description: str,
    source_type: str,
    source_id: str,
    lines: list[dict],
    created_by: str | None = None,
    reversal_of_source_id: str | None = None,
    commit: bool = True,
) -> JournalEntry:
    """Validate and record a balanced double-entry transaction in the general ledger."""

    # 1. Double-entry rule: Every entry must affect at least two accounts
    if len(lines) < 2:
        raise ValueError("A journal entry requires at least two lines.")

    normalized = []
    total_debit = Decimal("0")
    total_credit = Decimal("0")

    # 2. Validate every individual debit/credit line item
    for line in lines:
        debit = Decimal(str(line.get("debit", 0)))
        credit = Decimal(str(line.get("credit", 0)))

        # Amounts cannot be negative
        if debit < 0 or credit < 0:
            raise ValueError("Debit and credit amounts cannot be negative.")

        # A line must be EITHER a debit OR a credit (cannot be both or zero)
        if (debit > 0 and credit > 0) or (debit == 0 and credit == 0):
            raise ValueError(
                "Each line must have either a positive debit or a positive credit."
            )

        # Confirm the account exists in the Chart of Accounts
        account = db.get(ChartOfAccount, str(line["account_code"]))
        if account is None:
            raise ValueError(f"Unknown account: {line['account_code']}")

        # Ensure the account is active and is a postable account (not a category folder/group)
        if account.is_active != "Y" or account.is_group == "Y":
            raise ValueError(f"Account is inactive or is a group: {account.account_code}")

        # Accumulate totals to check balancing
        total_debit += debit
        total_credit += credit
        normalized.append((line, debit, credit))

    # 3. Balancing rule: Total Debits MUST exactly match Total Credits
    if total_debit != total_credit:
        raise ValueError(
            f"Journal is unbalanced: debits={total_debit}, credits={total_credit}"
        )

    # 4. Create the main journal entry header
    entry_id = f"JE-{uuid4().hex[:12].upper()}"
    entry = JournalEntry(
        entry_id=entry_id,
        entry_date=entry_date,
        posting_period=posting_period,
        financial_year=financial_year,
        description=description,
        source_type=source_type,
        source_id=source_id,
        status="POSTED",
        total_debit=total_debit,
        total_credit=total_credit,
        created_by=created_by,
        reversal_of_source_id=reversal_of_source_id,
    )

    try:
        # Save header first to obtain its foreign key context
        db.add(entry)
        db.flush()

        # 5. Insert each individual line item
        for index, (line, debit, credit) in enumerate(normalized, start=1):
            db.add(
                JournalLine(
                    line_id=f"JL-{uuid4().hex[:12].upper()}",
                    entry_id=entry_id,
                    line_no=index,
                    account_code=str(line["account_code"]),
                    debit=debit,
                    credit=credit,
                    cost_center_department_id=line.get(
                        "cost_center_department_id"
                    ),
                    line_description=line.get("line_description"),
                )
            )

        # Commit changes if requested, or leave in session transaction
        if commit:
            db.commit()
            db.refresh(entry)
        return entry
    except Exception:
        # If any step fails, roll back completely to keep ledger clean
        db.rollback()
        raise


def reverse_journal_entry(
    db: Session,
    entry_id: str,
    *,
    reversal_date: date,
    created_by: str | None = None,
    commit: bool = True,
) -> JournalEntry:
    """Cancel or correct a posted entry by generating an opposite reversing entry."""

    # 1. Fetch the original entry and verify it is eligible for reversal
    original = db.get(JournalEntry, entry_id)
    if original is None:
        raise ValueError(f"Journal entry not found: {entry_id}")
    if original.status != "POSTED":
        raise ValueError("Only posted entries can be reversed.")

    # 2. Prevent reversing the same entry more than once
    existing = db.scalar(
        select(JournalEntry).where(
            JournalEntry.reversal_of_source_id == original.entry_id
        )
    )
    if existing is not None:
        raise ValueError("This journal entry has already been reversed.")

    # 3. Read all lines from the original entry
    original_lines = db.scalars(
        select(JournalLine)
        .where(JournalLine.entry_id == original.entry_id)
        .order_by(JournalLine.line_no)
    ).all()

    # 4. Swap debits and credits: debits become credits, credits become debits
    reversal_lines = [
        {
            "account_code": line.account_code,
            "debit": line.credit,       # Swap: credit becomes debit
            "credit": line.debit,       # Swap: debit becomes credit
            "cost_center_department_id": line.cost_center_department_id,
            "line_description": f"Reversal: {line.line_description or original.description}",
        }
        for line in original_lines
    ]

    # 5. Post the new opposite entry to the ledger
    return create_journal_entry(
        db,
        entry_date=reversal_date,
        posting_period=reversal_date.strftime("%Y-%m"),
        financial_year=str(
            reversal_date.year if reversal_date.month >= 4 else reversal_date.year - 1
        ),
        description=f"Reversal of {original.entry_id}: {original.description}",
        source_type="REVERSAL",
        source_id=original.entry_id,
        lines=reversal_lines,
        created_by=created_by,
        reversal_of_source_id=original.entry_id,
        commit=commit,
    )


def account_balance(
    db: Session,
    account_code: str,
    as_of_date: date,
) -> Decimal:
    """Calculate the running balance of an account up to a specific cutoff date."""

    # Verify that the account exists
    account = db.get(ChartOfAccount, account_code)
    if account is None:
        raise ValueError(f"Unknown account: {account_code}")

    # Sum all debits and credits from posted journal entries on or before the given date
    result = db.execute(
        select(
            func.coalesce(func.sum(JournalLine.debit), 0),
            func.coalesce(func.sum(JournalLine.credit), 0),
        )
        .join(
            JournalEntry,
            JournalEntry.entry_id == JournalLine.entry_id,
        )
        .where(
            JournalLine.account_code == account_code,
            JournalEntry.status == "POSTED",
            JournalEntry.entry_date <= as_of_date,
        )
    ).one()

    debit_total = Decimal(str(result[0]))
    credit_total = Decimal(str(result[1]))

    # Adjust formula according to standard accounting rules:
    # - Debit-normal accounts (Assets, Expenses): Debit - Credit
    # - Credit-normal accounts (Liabilities, Equity, Income): Credit - Debit
    if account.normal_balance.upper() == "DEBIT":
        return debit_total - credit_total
    if account.normal_balance.upper() == "CREDIT":
        return credit_total - debit_total

    raise ValueError(
        f"Unsupported normal balance for account {account_code}: "
        f"{account.normal_balance}"
    )