import sys
import csv
from datetime import date
from pathlib import Path

# Add the project root to Python's import path BEFORE importing app
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.database import SessionLocal
from app.services.financial_reports_service import get_trial_balance


START_DATE = date(2025, 4, 1)
END_DATE = date(2026, 9, 30)

OUTPUT = PROJECT_ROOT / "data" / "ledger_export" / "trial_balance.csv"


def main():
    db = SessionLocal()

    try:
        report = get_trial_balance(db, START_DATE, END_DATE)

        OUTPUT.parent.mkdir(parents=True, exist_ok=True)

        with OUTPUT.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=["account_code", "debit", "credit"],
            )
            writer.writeheader()

            for account in report["accounts"]:
                writer.writerow({
                    "account_code": account["account_code"],
                    "debit": account["debit"],
                    "credit": account["credit"],
                })

        print(f"Exported {len(report['accounts'])} accounts to {OUTPUT}")
        print(f"Total debit:  {report['total_debit']}")
        print(f"Total credit: {report['total_credit']}")
        print(f"Difference:   {report['difference']}")

    finally:
        db.close()


if __name__ == "__main__":
    main()