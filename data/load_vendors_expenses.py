# Standard library imports for path manipulation, CSV parsing, environment variables, and system paths
from pathlib import Path
import csv
import os
import sys

# Date and decimal types for accurate parsing of dates and financial amounts
from datetime import date
from decimal import Decimal

# Third-party library imports for .env loading and database engine operations
from dotenv import load_dotenv
from sqlalchemy import create_engine, select

# Resolve the root project directory and CSV data directory relative to this script
PROJECT_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = PROJECT_DIR / "data" / "csv"

# Add the project root to sys.path to enable absolute imports of local packages
sys.path.insert(0, str(PROJECT_DIR))

# Import the mapped SQLAlchemy models
from app.models import Vendor, Expense

# Load database configuration from the local .env file
load_dotenv(PROJECT_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

# Guard clause to ensure the connection string is defined before initializing the engine
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from .env")

# Initialize the SQLAlchemy connection engine
engine = create_engine(DATABASE_URL)


def read_csv(filename, expected_columns):
    """Read a CSV file and validate that its headers match the expected database schema columns."""

    path = CSV_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"CSV not found: {path}")

    # Read file using utf-8-sig to automatically handle potential Byte Order Marks (BOM)
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        # Enforce exact match between CSV headers and expected database table columns
        if set(reader.fieldnames or []) != set(expected_columns):
            raise ValueError(
                f"Column mismatch in {filename}. "
                f"Expected: {sorted(expected_columns)}. "
                f"Found: {sorted(reader.fieldnames or [])}"
            )

        records = list(reader)

    return records


def parse_date(value):
    """Parse an ISO 8601 date string (YYYY-MM-DD) into a date object; return None if blank."""
    return date.fromisoformat(value) if value else None


def parse_decimal(value):
    """Convert a string representation of a currency value into a Decimal; fallback to 0."""
    return Decimal(value) if value else Decimal("0")


def load_data():
    """Load vendors and expenses from CSV into the database idempotently within a single transaction."""

    # Retrieve column names directly from the SQLAlchemy ORM table definitions
    vendor_columns = list(Vendor.__table__.columns.keys())

    # 'created_at' is excluded because the database/ORM automatically generates its default timestamp
    expense_columns = [
        column
        for column in Expense.__table__.columns.keys()
        if column != "created_at"
    ]

    # Read and validate CSV headers against the schema column definitions
    vendor_rows = read_csv("vendors.csv", vendor_columns)
    expense_rows = read_csv("expenses.csv", expense_columns)

    # Validate that primary keys are unique within the CSV input data
    vendor_ids = [row["vendor_id"] for row in vendor_rows]
    expense_ids = [row["expense_id"] for row in expense_rows]

    if len(vendor_ids) != len(set(vendor_ids)):
        raise ValueError("Duplicate vendor IDs in vendors.csv")

    if len(expense_ids) != len(set(expense_ids)):
        raise ValueError("Duplicate expense IDs in expenses.csv")

    # Validate that the composite business key (vendor_id + bill_reference) is unique in the CSV
    bill_keys = [
        (row["vendor_id"], row["bill_reference"])
        for row in expense_rows
    ]

    if len(bill_keys) != len(set(bill_keys)):
        raise ValueError("Duplicate vendor bill references in expenses.csv")

    # Cast raw string values from vendors.csv into typed Python representations
    vendors = []

    for row in vendor_rows:
        if row["is_active"] not in ("Y", "N"):
            raise ValueError(
                f"Invalid active flag for vendor {row['vendor_id']}"
            )

        vendors.append({
            **row,
            "payment_terms_days": int(row["payment_terms_days"]),
            "is_active": row["is_active"] == "Y",
            "city": row["city"] or None,
            "gst_registration": row["gst_registration"] or None,
        })

    # Map legacy CSV status labels to standardized internal database status codes
    expenses = []

    status_mapping = {
        "PAID": "PAID",
        "UNPAID": "APPROVED",
    }

    # Cast raw string values from expenses.csv into typed Python representations
    for row in expense_rows:
        if row["status"] not in status_mapping:
            raise ValueError(
                f"Invalid status for expense {row['expense_id']}"
            )

        expenses.append({
            "expense_id": row["expense_id"],
            "expense_date": parse_date(row["expense_date"]),
            "category_account": row["category_account"],
            "vendor_id": row["vendor_id"],
            "bill_reference": row["bill_reference"],
            "description": row["description"],
            "department_id": row["department_id"],
            "amount_excl_gst": parse_decimal(row["amount_excl_gst"]),
            "gst_rate_percent": parse_decimal(row["gst_rate_percent"]),
            "gst_amount": parse_decimal(row["gst_amount"]),
            "total_amount": parse_decimal(row["total_amount"]),
            "due_date": parse_date(row["due_date"]),
            "paid_date": parse_date(row["paid_date"]),
            "status": status_mapping[row["status"]],
            "payment_mode": row["payment_mode"] or None,
            "submitted_by": row["submitted_by"],
            "approved_by": row["approved_by"] or None,
            "ledger_entry_id": row["ledger_entry_id"] or None,
            "payment_ledger_entry_id": (
                row["payment_ledger_entry_id"] or None
            ),
        })

    # Counters to track insertion and skip metrics
    vendor_inserted = 0
    vendor_skipped = 0
    expense_inserted = 0
    expense_skipped = 0

    # Execute all database operations atomically inside a single commit/rollback transaction block
    with engine.begin() as connection:

        # Fetch existing vendor IDs from the database to prevent duplicate key errors
        existing_vendor_ids = set(
            connection.execute(
                select(Vendor.vendor_id)
            ).scalars().all()
        )

        # Fetch existing expense IDs from the database to prevent duplicate key errors
        existing_expense_ids = set(
            connection.execute(
                select(Expense.expense_id)
            ).scalars().all()
        )

        # Fetch existing (vendor_id, bill_reference) pairs to detect existing duplicate bills
        existing_bill_keys = set(
            connection.execute(
                select(
                    Expense.vendor_id,
                    Expense.bill_reference
                )
            ).all()
        )

        # Filter out vendors that already exist in the database
        new_vendors = [
            row for row in vendors
            if row["vendor_id"] not in existing_vendor_ids
        ]

        vendor_skipped = len(vendors) - len(new_vendors)

        # Bulk insert new vendor records if any exist
        if new_vendors:
            connection.execute(
                Vendor.__table__.insert(),
                new_vendors
            )

        vendor_inserted = len(new_vendors)

        # Combine preexisting and newly inserted vendor IDs to validate foreign key integrity
        known_vendor_ids = existing_vendor_ids | {
            row["vendor_id"] for row in new_vendors
        }

        # Validate that every expense references a known vendor before inserting
        for row in expenses:
            if row["vendor_id"] not in known_vendor_ids:
                raise ValueError(
                    f"Unknown vendor {row['vendor_id']} "
                    f"for expense {row['expense_id']}"
                )

        # Deduplicate expenses against existing IDs and composite bill keys
        new_expenses = []

        for row in expenses:
            if row["expense_id"] in existing_expense_ids:
                expense_skipped += 1
                continue

            bill_key = (row["vendor_id"], row["bill_reference"])

            if bill_key in existing_bill_keys:
                raise ValueError(
                    f"Duplicate existing vendor bill: {bill_key}"
                )

            new_expenses.append(row)
            existing_bill_keys.add(bill_key)

        # Bulk insert new expense records if any exist
        if new_expenses:
            connection.execute(
                Expense.__table__.insert(),
                new_expenses
            )

        expense_inserted = len(new_expenses)

        # Post-insertion check: verify that all IDs from CSVs are now present in the database
        final_vendor_ids = set(
            connection.execute(
                select(Vendor.vendor_id)
            ).scalars().all()
        )

        final_expense_ids = set(
            connection.execute(
                select(Expense.expense_id)
            ).scalars().all()
        )

        if not set(vendor_ids).issubset(final_vendor_ids):
            raise RuntimeError("Vendor row verification failed")

        if not set(expense_ids).issubset(final_expense_ids):
            raise RuntimeError("Expense row verification failed")

    # Output execution summary metrics to stdout
    print("\nVendor and Expense Loading Results")
    print("-" * 50)
    print(f"Vendors inserted:       {vendor_inserted}")
    print(f"Vendors skipped:        {vendor_skipped}")
    print(f"Expenses inserted:      {expense_inserted}")
    print(f"Expenses skipped:       {expense_skipped}")
    print("-" * 50)
    print("SUCCESS: All source records are present.")


if __name__ == "__main__":
    try:
        load_data()
    finally:
        # Ensure connection pool resources are cleaned up on exit
        engine.dispose()