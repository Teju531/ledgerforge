from pathlib import Path
import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, delete, update, select, func

import sys

# Project paths and database connection
PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))
CSV_DIR = PROJECT_DIR / "data" / "csv"

from app.models import (
    Base,
    Department,
    Role,
    Employee,
    EmployeeAssignment,
)





load_dotenv(PROJECT_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from .env")

engine = create_engine(DATABASE_URL)


# CSV filename -> SQLAlchemy model
FILES = [
    ("departments.csv", Department),
    ("roles.csv", Role),
    ("employees.csv", Employee),
    ("employee_assignment.csv", EmployeeAssignment),
]


def clean_value(value):
    """Convert pandas missing values into Python None."""
    if pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()

    return value


def read_csv(filename, model):
    """Read a CSV and validate its columns."""
    path = CSV_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    df = pd.read_csv(path)

    table = model.__table__
    expected = set(table.columns.keys())
    actual = set(df.columns)

    missing = expected - actual
    extra = actual - expected

    if missing or extra:
        raise ValueError(
            f"Column mismatch in {filename}. "
            f"Missing columns: {sorted(missing)}. "
            f"Extra columns: {sorted(extra)}."
        )

    # Arrange columns in database model order.
    df = df[list(table.columns.keys())]

    # Convert date and timestamp columns.
    for column in table.columns:
        if column.name not in df.columns:
            continue

        python_type = column.type.python_type

        if python_type in (pd.Timestamp,):
            df[column.name] = pd.to_datetime(
                df[column.name], errors="raise"
            )

        elif python_type.__name__ in ("date", "datetime"):
            df[column.name] = pd.to_datetime(
                df[column.name], errors="raise"
            )

            if python_type.__name__ == "date":
                df[column.name] = df[column.name].dt.date
            else:
                df[column.name] = (
                    df[column.name].dt.to_pydatetime()
                )

    # Convert missing values to None.
    records = [
        {
            key: clean_value(value)
            for key, value in record.items()
        }
        for record in df.to_dict(orient="records")
    ]

    return records, len(df)


def load_data():
    """Load all four CSVs in one transaction."""
    datasets = {}

    # Read and validate every CSV before changing the database.
    for filename, model in FILES:
        records, csv_count = read_csv(filename, model)
        datasets[model] = (records, csv_count)

    counts = []

    with engine.begin() as connection:
        # Delete child tables before parent tables.
        for model in (
            EmployeeAssignment,
            Employee,
            Role,
            Department,
        ):
            connection.execute(delete(model.__table__))

        # Load parent tables first.
        for model in (Department, Role):
            records, csv_count = datasets[model]

            if records:
                connection.execute(
                    model.__table__.insert(),
                    records,
                )

            counts.append(
                (model.__tablename__, csv_count, len(records))
            )

        # Insert employees before assigning their managers.
        records, csv_count = datasets[Employee]

        manager_ids = {
            record["employee_id"]: record["manager_id"]
            for record in records
        }

        employee_rows = [
            {**record, "manager_id": None}
            for record in records
        ]

        if employee_rows:
            connection.execute(
                Employee.__table__.insert(),
                employee_rows,
            )

        # Set manager IDs after every employee exists.
        for employee_id, manager_id in manager_ids.items():
            if manager_id is not None:
                connection.execute(
                    update(Employee.__table__)
                    .where(
                        Employee.__table__.c.employee_id
                        == employee_id
                    )
                    .values(manager_id=manager_id)
                )

        counts.append(
            (Employee.__tablename__, csv_count, len(records))
        )

        # Load employee assignment history last.
        records, csv_count = datasets[EmployeeAssignment]

        if records:
            connection.execute(
                EmployeeAssignment.__table__.insert(),
                records,
            )

        counts.append(
            (
                EmployeeAssignment.__tablename__,
                csv_count,
                len(records),
            )
        )

        # Verify database row counts before committing.
        for table_name, csv_count, _ in counts:
            table = Base.metadata.tables[table_name]

            db_count = connection.execute(
                select(func.count()).select_from(table)
            ).scalar_one()

            if db_count != csv_count:
                raise RuntimeError(
                    f"{table_name}: CSV has {csv_count} rows, "
                    f"database has {db_count}"
                )

    # Print results only after the transaction commits.
    print("\nCSV loading results")
    print("-" * 55)
    print(f"{'Table':<25}{'CSV rows':>12}{'Loaded rows':>15}")
    print("-" * 55)

    for table_name, csv_count, loaded_count in counts:
        print(
            f"{table_name:<25}"
            f"{csv_count:>12}"
            f"{loaded_count:>15}"
        )

    print("-" * 55)
    print("SUCCESS: All row counts match.")


if __name__ == "__main__":
    try:
        load_data()
    finally:
        engine.dispose()
