
# Standard library imports for date manipulation and arbitrary-precision decimal math
from datetime import date
from decimal import Decimal

# SQLAlchemy SQL aggregation functions and database session typing
from sqlalchemy import func
from sqlalchemy.orm import Session

# Local application database models for ledger reporting
from app.models.chart_of_account import ChartOfAccount
from app.models.journal_entry import JournalEntry
from app.models.journal_line import JournalLine

# Standard baseline zero monetary constant
ZERO = Decimal("0.00")
MONEY_PLACES = Decimal("0.01")


def _account_totals(db: Session, start_date=None, end_date=None):
    """
    Aggregate posted debit and credit totals grouped by individual active accounts.

    Performs an outer join against journal lines and headers so that all active,
    non-group accounts appear in the report even if they have no posted transaction activity.

    Applies optional date range boundaries and filters exclusively for POSTED journal entries.
    """
    query = (
        db.query(
            ChartOfAccount.account_code,
            ChartOfAccount.account_name,
            ChartOfAccount.account_type,
            ChartOfAccount.normal_balance,
            func.coalesce(func.sum(JournalLine.debit), 0).label("debit"),
            func.coalesce(func.sum(JournalLine.credit), 0).label("credit"),
        )
        .outerjoin(
            JournalLine,
            JournalLine.account_code == ChartOfAccount.account_code,
        )
        .outerjoin(
            JournalEntry,
            JournalEntry.entry_id == JournalLine.entry_id,
        )
        .filter(
            # Exclude rollup parent header folders; report only on postable leaf accounts
            ChartOfAccount.is_group == "N",
            ChartOfAccount.is_active == "Y",
        )
    )

    # Optional start date boundary (preserves non-transacted accounts via NULL entry_id check)
    if start_date:
        query = query.filter(
            (JournalEntry.entry_id.is_(None))
            | (JournalEntry.entry_date >= start_date)
        )

    # Optional end date boundary
    if end_date:
        query = query.filter(
            (JournalEntry.entry_id.is_(None))
            | (JournalEntry.entry_date <= end_date)
        )

    # Restrict transactions strictly to finalized/posted journal entries
    query = query.filter(
        (JournalEntry.entry_id.is_(None))
        | (JournalEntry.status == "POSTED")
    )

    # Group aggregated sum projections across chart of accounts dimensions
    rows = (
        query.group_by(
            ChartOfAccount.account_code,
            ChartOfAccount.account_name,
            ChartOfAccount.account_type,
            ChartOfAccount.normal_balance,
        )
        .order_by(ChartOfAccount.account_code)
        .all()
    )

    return rows


def _money(value):
    """
    Convert database numeric values into Decimal monetary amounts
    and consistently round them to two decimal places.
    """
    return Decimal(str(value or 0)).quantize(MONEY_PLACES)


def get_trial_balance(db: Session, start_date: date, end_date: date):
    """
    Generate a Trial Balance report verifying that total debits match total credits.

    Quantizes all aggregated balances to 2 decimal places and computes the net difference
    to confirm ledger balancing integrity across the specified period.
    """
    if start_date > end_date:
        raise ValueError("Start date cannot be after end date")

    rows = _account_totals(db, start_date, end_date)

    accounts = []
    total_debit = ZERO
    total_credit = ZERO

    # Quantize and aggregate debit and credit columns
    for row in rows:
        debit = _money(row.debit)
        credit = _money(row.credit)

        accounts.append({
            "account_code": row.account_code,
            "account_name": row.account_name,
            "account_type": row.account_type,
            "debit": debit,
            "credit": credit,
        })

        total_debit += debit
        total_credit += credit

    return {
        "start_date": start_date,
        "end_date": end_date,
        "accounts": accounts,
        "total_debit": total_debit,
        "total_credit": total_credit,
        "difference": total_debit - total_credit,
    }


def get_profit_loss(
    db: Session,
    start_date: date,
    end_date: date,
    department_id: str | None = None,
):
    """
    Generate a Profit and Loss (Income Statement) report for a designated period.

    Computes net income (Credit - Debit) and expenses (Debit - Credit) from posted
    transactions, optionally filtered by cost-center department identifier.
    """
    if start_date > end_date:
        raise ValueError("Start date cannot be after end date")

    # Query exclusively for active nominal accounts (INCOME and EXPENSE) with posted lines
    query = (
        db.query(
            ChartOfAccount.account_code,
            ChartOfAccount.account_name,
            ChartOfAccount.account_type,
            func.coalesce(func.sum(JournalLine.debit), 0).label("debit"),
            func.coalesce(func.sum(JournalLine.credit), 0).label("credit"),
        )
        .join(
            JournalLine,
            JournalLine.account_code == ChartOfAccount.account_code,
        )
        .join(
            JournalEntry,
            JournalEntry.entry_id == JournalLine.entry_id,
        )
        .filter(
            ChartOfAccount.is_group == "N",
            ChartOfAccount.is_active == "Y",
            ChartOfAccount.account_type.in_(["INCOME", "EXPENSE"]),
            JournalEntry.status == "POSTED",
            JournalEntry.entry_date >= start_date,
            JournalEntry.entry_date <= end_date,
        )
    )

    # Optional department-level cost-center filtering
    if department_id:
        query = query.filter(
            JournalLine.cost_center_department_id == department_id
        )

    rows = (
        query.group_by(
            ChartOfAccount.account_code,
            ChartOfAccount.account_name,
            ChartOfAccount.account_type,
        )
        .order_by(ChartOfAccount.account_code)
        .all()
    )

    income_accounts = []
    expense_accounts = []
    total_income = ZERO
    total_expenses = ZERO

    # Apply normal balance conventions:
    # - Income: normal balance is CREDIT (Amount = Credit - Debit)
    # - Expenses: normal balance is DEBIT (Amount = Debit - Credit)
    for row in rows:
        debit = _money(row.debit)
        credit = _money(row.credit)

        if row.account_type == "INCOME":
            amount = credit - debit
            total_income += amount

            income_accounts.append({
                "account_code": row.account_code,
                "account_name": row.account_name,
                "amount": amount,
            })

        elif row.account_type == "EXPENSE":
            amount = debit - credit
            total_expenses += amount

            expense_accounts.append({
                "account_code": row.account_code,
                "account_name": row.account_name,
                "amount": amount,
            })

    return {
        "start_date": start_date,
        "end_date": end_date,
        "department_id": department_id,
        "income": income_accounts,
        "expenses": expense_accounts,
        "total_income": total_income,
        "total_expenses": total_expenses,
        "net_profit": total_income - total_expenses,
    }


def get_balance_sheet(db: Session, as_of_date: date):
    """
    Generate a Balance Sheet statement reflecting financial position as of a cutoff date.

    Categorizes cumulative account balances into Assets, Liabilities, and Equity based
    on the accounting equation.

    Calculates cumulative unclosed profit from income and expense accounts and includes
    that amount in the accounting equation without double-counting group accounts.
    """
    # Cumulative balances up to the specified valuation cutoff date
    rows = _account_totals(db, end_date=as_of_date)

    assets = []
    liabilities = []
    equity = []

    total_assets = ZERO
    total_liabilities = ZERO
    total_equity = ZERO
    current_profit = ZERO

    for row in rows:
        debit = _money(row.debit)
        credit = _money(row.credit)

        # Calculate balances using the accounting classification.
        # Assets are debit-positive, including contra-assets such as accumulated depreciation.
        # Liabilities and Equity are credit-positive.
        if row.account_type == "ASSET":
            balance = debit - credit

        elif row.account_type in ("LIABILITY", "EQUITY"):
            balance = credit - debit

        else:
            balance = ZERO

        item = {
            "account_code": row.account_code,
            "account_name": row.account_name,
            "balance": _money(balance),
        }

        # Partition accounts into fundamental accounting equation classifications
        if row.account_type == "ASSET":
            assets.append(item)
            total_assets += balance

        elif row.account_type == "LIABILITY":
            liabilities.append(item)
            total_liabilities += balance

        elif row.account_type == "EQUITY":
            equity.append(item)
            total_equity += balance

        # Include cumulative unclosed income in current profit
        elif row.account_type == "INCOME":
            current_profit += credit - debit

        # Deduct cumulative expenses from current profit
        elif row.account_type == "EXPENSE":
            current_profit -= debit - credit

    # Round final aggregated monetary values to two decimal places
    total_assets = _money(total_assets)
    total_liabilities = _money(total_liabilities)
    total_equity = _money(total_equity)
    current_profit = _money(current_profit)

    # Calculate the final difference using the complete accounting equation
    balance_difference = _money(
        total_assets
        - total_liabilities
        - total_equity
        - current_profit
    )

    return {
        "as_of_date": as_of_date,
        "assets": assets,
        "liabilities": liabilities,
        "equity": equity,
        "total_assets": total_assets,
        "total_liabilities": total_liabilities,
        "total_equity": total_equity,
        "current_profit": current_profit,
        "balance_difference": balance_difference,
    }
