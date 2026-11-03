import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.database import SessionLocal
from app.models.payroll import PayrollItem, PayrollRun

OUTPUT = ROOT / "output" / "payroll_calculated.csv"

EXPORT_COLUMNS = [
    "run_id",
    "employee_id",
    "gross_pay",
    "total_deductions",
    "net_pay",
    "earned_fixed_pay",
    "overtime_pay",
    "variable_pay",
    "pf_employee",
    "esi_employee",
    "professional_tax",
    "tds",
    "other_deductions",
    "pf_employer",
    "esi_employer",
    "employer_cost",
]

MONEY_COLUMNS = EXPORT_COLUMNS[2:]
HISTORICAL_START = date(2025, 4, 1)
HISTORICAL_END = date(2026, 9, 30)
EXPECTED_ROWS = 7340
EXPECTED_RUNS = 18


def main():
    with SessionLocal() as db:
        payroll_items = (
            db.query(PayrollItem)
            .join(
                PayrollRun,
                PayrollItem.run_id == PayrollRun.run_id,
            )
            .filter(
                PayrollRun.period_start >= HISTORICAL_START,
                PayrollRun.period_start <= HISTORICAL_END,
                PayrollRun.status == "completed",
            )
            .order_by(
                PayrollItem.run_id,
                PayrollItem.employee_id,
            )
            .all()
        )

        rows = []
        for item in payroll_items:
            row = {
                column: getattr(item, column)
                for column in EXPORT_COLUMNS
            }
            for column in MONEY_COLUMNS:
                row[column] = format(Decimal(str(row[column])), ".2f")
            rows.append(row)

    run_count = len({row["run_id"] for row in rows})
    if len(rows) != EXPECTED_ROWS or run_count != EXPECTED_RUNS:
        raise ValueError(
            f"Expected {EXPECTED_ROWS} rows across {EXPECTED_RUNS} runs; "
            f"found {len(rows)} rows across {run_count} runs"
        )

    export = pd.DataFrame(rows, columns=EXPORT_COLUMNS)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    export.to_csv(OUTPUT, index=False)

    print(f"Processed rows: {len(export)}")
    print(f"Payroll runs: {run_count}")
    print(f"Saved output: {OUTPUT}")


if __name__ == "__main__":
    main()
