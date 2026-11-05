
# Standard library imports
import sys
import csv
from decimal import Decimal
from pathlib import Path

# Add project root before importing application modules
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Application imports
from app.database import SessionLocal
from app.models.payroll_parameter import PayrollParameter

# CSV directory
CSV_DIR = PROJECT_ROOT / "data" / "csv"


def read_csv(filename):
    """Read CSV records using UTF-8-SIG encoding."""
    with (CSV_DIR / filename).open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:
        return list(csv.DictReader(file))


def load_payroll_parameters(db):
    """
    Import PT and overtime configuration values.

    Values are imported for FY2025-26 and FY2026-27.
    Existing records are not overwritten.
    """

    existing = db.query(PayrollParameter).first()

    if existing:
        raise ValueError(
            "Payroll parameters already exist. Import cancelled."
        )

    rows = read_csv("statutory_rates.csv")

    parameter_names = {
        "PT_MONTHLY",
        "PT_GROSS_THRESHOLD",
        "OT_MULTIPLIER",
        "OT_MONTHLY_CAP_HOURS",
        "WORKING_HOURS_PER_MONTH",
    }

    financial_years = [
        "FY2025-26",
        "FY2026-27",
    ]

    records = []

    values = {}

    for row in rows:
        name = row["parameter"].strip().upper()

        if name in parameter_names:
            values[name] = Decimal(row["value"])

    missing = parameter_names - values.keys()

    if missing:
        raise ValueError(
            f"Missing payroll parameters: {sorted(missing)}"
        )

    for financial_year in financial_years:
        for name, value in values.items():
            records.append(
                PayrollParameter(
                    financial_year=financial_year,
                    parameter_name=name,
                    parameter_value=value,
                    is_active=True,
                )
            )

    db.add_all(records)

    return len(records)


def main():
    """Import payroll parameters in a single database transaction."""

    db = SessionLocal()

    try:
        payroll_parameter_count = load_payroll_parameters(db)

        db.commit()

        print("Payroll parameters imported successfully.")
        print(f"Payroll parameters: {payroll_parameter_count}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
