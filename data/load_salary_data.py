from pathlib import Path
import os
import sys
from decimal import Decimal
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, select, func

PROJECT_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = PROJECT_DIR / "data" / "csv"
sys.path.insert(0, str(PROJECT_DIR))

from app.models import (
    SalaryComponent,
    SalaryRevision,
    SalaryStructure,
)

load_dotenv(PROJECT_DIR / ".env")
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from .env")

engine = create_engine(DATABASE_URL)

FILES = [
    ("salary_components.csv", SalaryComponent),
    ("salary_revisions.csv", SalaryRevision),
    ("salary_structures.csv", SalaryStructure),
]


def clean_value(value):
    if pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()

    return value


def read_csv(filename, model):
    path = CSV_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"CSV not found: {path}")

    df = pd.read_csv(path, dtype=str, keep_default_na=True)

    expected = set(model.__table__.columns.keys())
    actual = set(df.columns)

    if expected != actual:
        raise ValueError(
            f"{filename} column mismatch. "
            f"Missing: {sorted(expected - actual)}; "
            f"Extra: {sorted(actual - expected)}"
        )

    df = df[list(model.__table__.columns.keys())]
    records = []

    for row in df.to_dict(orient="records"):
        record = {}

        for column in model.__table__.columns:
            name = column.name
            value = clean_value(row[name])

            if value is None:
                record[name] = None
                continue

            type_name = column.type.python_type.__name__

            if type_name == "bool":
                value = value.strip().upper()

                if value in ("Y", "TRUE", "1"):
                    value = True
                elif value in ("N", "FALSE", "0"):
                    value = False
                else:
                    raise ValueError(
                        f"Invalid Boolean in {filename}: "
                        f"{name}={value!r}"
                    )

            elif type_name == "date":
                value = pd.to_datetime(
                    value, errors="raise"
                ).date()

            elif type_name == "datetime":
                value = pd.to_datetime(
                    value, errors="raise"
                ).to_pydatetime()

            elif type_name == "Decimal":
                value = Decimal(str(value).strip())

            elif type_name == "int":
                value = int(value)

            elif type_name == "float":
                value = float(value)

            record[name] = value

        records.append(record)

    return records


def load_salary_data():
    # Read and validate every CSV before writing anything.
    datasets = {
        model: read_csv(filename, model)
        for filename, model in FILES
    }

    counts = []

    with engine.begin() as connection:
        # Refuse to overwrite existing salary records.
        for model in (SalaryComponent, SalaryRevision, SalaryStructure):
            existing = connection.execute(
                select(func.count()).select_from(model.__table__)
            ).scalar_one()

            if existing:
                raise RuntimeError(
                    f"{model.__tablename__} already contains "
                    f"{existing} rows. Nothing was inserted. "
                    "Inspect the database before deciding how to proceed."
                )

        # Insert in foreign-key dependency order.
        for model in (SalaryComponent, SalaryRevision, SalaryStructure):
            records = datasets[model]

            if records:
                connection.execute(
                    model.__table__.insert(),
                    records,
                )

            actual_count = connection.execute(
                select(func.count()).select_from(model.__table__)
            ).scalar_one()

            if actual_count != len(records):
                raise RuntimeError(
                    f"{model.__tablename__}: expected {len(records)} "
                    f"rows, found {actual_count}"
                )

            counts.append((model.__tablename__, len(records)))

    print("\nSalary CSV loading results")
    print("-" * 45)

    for table_name, count in counts:
        print(f"{table_name:<25} {count:>10} rows")

    print("-" * 45)
    print("SUCCESS: All salary records loaded.")


if __name__ == "__main__":
    try:
        load_salary_data()
    finally:
        engine.dispose()
