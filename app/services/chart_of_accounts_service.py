'''THIS FILE IS USED FOR MANAGING THE CHART OF ACCOUNTS IN THE ACCOUNTING SYSTEM.
IT PROVIDES FUNCTIONS TO LOAD ACCOUNTS FROM A CSV FILE, RETRIEVE ALL ACCOUNTS,
 AND ENSURE DATA INTEGRITY DURING IMPORTS.'''
import csv
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chart_of_account import ChartOfAccount


def load_chart_of_accounts(
    db: Session,
    csv_path: str | Path = "data/csv/chart_of_accounts.csv",
) -> int:
    """Read accounts from a CSV file and insert new ones into the database (skips existing)."""

    # 1. Verify the CSV file path exists on disk
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"Chart of accounts CSV not found: {path}")

    added = 0

    try:
        # Open CSV with utf-8-sig to automatically handle potential Excel BOM markers
        with path.open("r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)

            # 2. Ensure all mandatory accounting headers exist in the CSV file
            required_columns = {
                "account_code",
                "account_name",
                "account_type",
                "normal_balance",
                "parent_code",
                "is_group",
                "statement",
                "is_active",
            }

            if not reader.fieldnames or not required_columns.issubset(
                set(reader.fieldnames)
            ):
                raise ValueError(
                    "Chart of accounts CSV is missing required columns."
                )

            # 3. Process each account row from the CSV
            for row in reader:
                account_code = row["account_code"].strip()

                # Basic validation: Account code cannot be blank
                if not account_code:
                    raise ValueError("CSV contains an empty account code.")

                # Deduplication check: Skip accounts that already exist in the database
                existing = db.get(ChartOfAccount, account_code)
                if existing is not None:
                    continue

                # Prepare the new ChartOfAccount record with cleaned whitespace
                account = ChartOfAccount(
                    account_code=account_code,
                    account_name=row["account_name"].strip(),
                    account_type=row["account_type"].strip(),
                    normal_balance=row["normal_balance"].strip().upper(),
                    parent_code=row["parent_code"].strip() or None,
                    is_group=row["is_group"].strip().upper(),
                    statement=row["statement"].strip() or None,
                    is_active=row["is_active"].strip().upper(),
                )

                # Accounting rule: Normal balance must be either DEBIT or CREDIT
                if account.normal_balance not in {"DEBIT", "CREDIT"}:
                    raise ValueError(
                        f"Invalid normal balance for account {account_code}"
                    )

                # Add to current database session
                db.add(account)
                added += 1

        # 4. Save all newly inserted accounts in a single commit
        db.commit()
        return added

    except Exception:
        # Roll back changes if any error occurs to avoid partial imports
        db.rollback()
        raise


def get_chart_of_accounts(db: Session) -> list[ChartOfAccount]:
    """Retrieve all accounts from the database sorted in ascending order by account_code."""

    return list(
        db.scalars(
            select(ChartOfAccount).order_by(ChartOfAccount.account_code)
        ).all()
    )