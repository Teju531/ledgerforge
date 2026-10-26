import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

# Add the project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.database import engine
from app.models import Base
import app.models  # Ensure all model tables are registered


DATA_DIR = PROJECT_ROOT / "data" / "csv"
CHUNK_SIZE = 10_000

DATE_COLUMNS = {
    "attendance_date",
    "start_date",
    "end_date",
    "applied_on",
    "decided_on",
    "as_of_date",
    "holiday_date",
}

TIME_COLUMNS = {"check_in", "check_out"}

# Parent tables are loaded before the tables that reference them.
LOAD_ORDER = [
    "leave_types",
    "holidays",
    "leave_balances",
    "leave_requests",
    "attendance",
]

# Delete child records before their referenced parent records.
CLEAR_ORDER = [
    "attendance",
    "leave_requests",
    "leave_balances",
    "holidays",
    "leave_types",
]

NUMERIC_COLUMNS = {
    "annual_quota_days",
    "max_carry_forward_days",
    "cl_entitlement",
    "cl_used",
    "cl_balance",
    "sl_entitlement",
    "sl_used",
    "sl_balance",
    "el_used_fy",
    "el_balance",
    "pending_days",
    "days",
    "hours_worked",
    "overtime_hours",
}


def clean_value(column, value):
    """Convert CSV values into Python values suitable for SQLAlchemy."""
    if pd.isna(value) or value == "":
        return None

    if column in DATE_COLUMNS:
        return pd.to_datetime(value).date()

    if column in TIME_COLUMNS:
        time_text = str(value).strip()
        parts = time_text.split(":")

        if len(parts) != 2:
            raise ValueError(f"Invalid time value: {time_text}")

        try:
            hours, minutes = map(int, parts)
        except ValueError as exc:
            raise ValueError(
                f"Invalid time value: {time_text}"
            ) from exc

        if not (0 <= minutes <= 59 and 0 <= hours <= 47):
            raise ValueError(f"Invalid time value: {time_text}")

        # PostgreSQL TIME cannot store 24:25.
        # Normalize extended times to a valid clock time.
        normalized_time = f"{hours % 24:02d}:{minutes:02d}"

        return datetime.strptime(normalized_time, "%H:%M").time()

    if column in NUMERIC_COLUMNS:
        return float(value)

    return value


def clean_records(dataframe):
    """Convert a DataFrame into cleaned dictionaries."""
    records = dataframe.to_dict(orient="records")

    for record in records:
        for column, value in record.items():
            record[column] = clean_value(column, value)

    return records


def validate_columns(dataframe, table_name, filename):
    """Ensure CSV columns match the SQLAlchemy table."""
    expected_columns = set(
        Base.metadata.tables[table_name].columns.keys()
    )
    actual_columns = set(dataframe.columns)

    if actual_columns != expected_columns:
        raise ValueError(
            f"Column mismatch in {filename}. "
            f"Missing: {expected_columns - actual_columns}; "
            f"unexpected: {actual_columns - expected_columns}"
        )


def load_regular_file(connection, table_name):
    """Load a smaller CSV file in one batch."""
    csv_path = DATA_DIR / f"{table_name}.csv"

    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    dataframe = pd.read_csv(csv_path)
    validate_columns(dataframe, table_name, csv_path.name)

    records = clean_records(dataframe)

    if records:
        connection.execute(
            Base.metadata.tables[table_name].insert(),
            records,
        )

    print(f"{table_name}: loaded {len(records):,} rows")


def load_attendance(connection):
    """Load attendance.csv in batches of CHUNK_SIZE."""
    csv_path = DATA_DIR / "attendance.csv"

    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    table = Base.metadata.tables["attendance"]
    total = 0

    for dataframe in pd.read_csv(
        csv_path,
        chunksize=CHUNK_SIZE,
    ):
        validate_columns(dataframe, "attendance", csv_path.name)

        records = clean_records(dataframe)

        if records:
            connection.execute(table.insert(), records)

        total += len(records)
        print(f"Attendance progress: {total:,} rows")

    print(f"attendance: loaded {total:,} rows")


def main():
    """Replace data only in the five attendance and leave tables."""
    print("Starting attendance and leave CSV import...")

    # All deletes and inserts are in one transaction.
    # If an error occurs, the transaction is rolled back.
    with engine.begin() as connection:
        for table_name in CLEAR_ORDER:
            connection.execute(
                Base.metadata.tables[table_name].delete()
            )

        for table_name in LOAD_ORDER:
            if table_name == "attendance":
                load_attendance(connection)
            else:
                load_regular_file(connection, table_name)

    print("\nAttendance and leave CSV import completed successfully.")


if __name__ == "__main__":
    try:
        main()
    finally:
        engine.dispose()
