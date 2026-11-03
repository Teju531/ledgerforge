import csv
import sys
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.database import SessionLocal
from app.models.payroll import PayrollItem, PayrollRun

REFERENCE = ROOT / "data" / "csv" / "payroll_items.csv"
HISTORICAL_START = date(2025, 4, 1)
HISTORICAL_END = date(2026, 9, 30)
EXPECTED_ROWS = 7340
EXPECTED_RUNS = 18
MONEY_COLUMNS = (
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
)

LEDGER_TOTALS = text("""
    SELECT
        je.source_id AS run_id,
        SUM(jl.debit) AS ledger_expense_debits
    FROM journal_entries je
    JOIN journal_lines jl ON jl.entry_id = je.entry_id
    WHERE je.source_type = 'PAYROLL_RUN'
      AND jl.account_code IN ('5001', '5002', '5003', '5004', '5005')
    GROUP BY je.source_id
""")


def load_reference():
    with REFERENCE.open("r", newline="", encoding="utf-8-sig") as file:
        rows = csv.DictReader(file)
        if not rows.fieldnames or not {"run_id", "employee_id", *MONEY_COLUMNS}.issubset(
            rows.fieldnames
        ):
            raise ValueError(f"Unexpected payroll columns in {REFERENCE}")

        reference = {}
        for row in rows:
            key = (row["run_id"], row["employee_id"])
            if key in reference:
                raise ValueError(f"Duplicate historical payroll key: {key}")
            reference[key] = row

    if len(reference) != EXPECTED_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_ROWS} reference rows, found {len(reference)}"
        )
    return reference


def main():
    reference = load_reference()

    with SessionLocal() as db:
        with db.begin():
            items = (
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
            runs = (
                db.query(PayrollRun)
                .filter(
                    PayrollRun.period_start >= HISTORICAL_START,
                    PayrollRun.period_start <= HISTORICAL_END,
                    PayrollRun.status == "completed",
                )
                .all()
            )

            keys = [(item.run_id, item.employee_id) for item in items]
            if len(items) != EXPECTED_ROWS or len(set(keys)) != EXPECTED_ROWS:
                raise ValueError(
                    f"Expected {EXPECTED_ROWS} unique historical database items; "
                    f"found {len(items)} rows and {len(set(keys))} unique keys"
                )
            if len(runs) != EXPECTED_RUNS:
                raise ValueError(
                    f"Expected {EXPECTED_RUNS} completed historical runs; "
                    f"found {len(runs)}"
                )
            if set(keys) != set(reference):
                raise ValueError(
                    "Historical payroll keys differ between PostgreSQL and CSV "
                    f"(database-only: {len(set(keys) - set(reference))}, "
                    f"CSV-only: {len(set(reference) - set(keys))})"
                )

            reference_totals = defaultdict(Decimal)
            for key, row in reference.items():
                reference_totals[key[0]] += Decimal(row["employer_cost"])
            ledger_rows = db.execute(LEDGER_TOTALS).mappings().all()
            ledger_totals = {
                row["run_id"]: Decimal(row["ledger_expense_debits"])
                for row in ledger_rows
            }
            if len(reference_totals) != EXPECTED_RUNS:
                raise ValueError(
                    f"Expected {EXPECTED_RUNS} runs in the CSV; "
                    f"found {len(reference_totals)}"
                )
            missing_ledger_runs = set(reference_totals) - set(ledger_totals)
            if missing_ledger_runs:
                raise ValueError(
                    "Reference payroll runs are missing from the ledger: "
                    f"{sorted(missing_ledger_runs)}"
                )
            incorrect_runs = {
                run_id: (reference_totals[run_id], ledger_totals[run_id])
                for run_id in reference_totals
                if abs(reference_totals[run_id] - ledger_totals[run_id])
                >= Decimal("0.01")
            }
            if incorrect_runs:
                raise ValueError(
                    "Reference employer costs do not reconcile with the ledger: "
                    f"{incorrect_runs}"
                )

            mismatches = Counter()
            updates = 0
            for item in items:
                row = reference[(item.run_id, item.employee_id)]
                for column in MONEY_COLUMNS:
                    if Decimal(str(getattr(item, column))) != Decimal(row[column]):
                        mismatches[column] += 1
                if Decimal(str(item.employer_cost)) != Decimal(
                    row["employer_cost"]
                ):
                    item.employer_cost = Decimal(row["employer_cost"])
                    updates += 1

            db.flush()
            if any(
                Decimal(str(item.employer_cost))
                != Decimal(
                    reference[(item.run_id, item.employee_id)]["employer_cost"]
                )
                for item in items
            ):
                raise RuntimeError("Employer-cost verification failed")

    print(f"Validated {len(items)} rows across {len(runs)} payroll runs.")
    print(f"Reference employer cost reconciles with the ledger for all {len(runs)} runs.")
    print(f"Updated employer_cost on {updates} historical payroll items.")
    other_mismatches = {
        column: count
        for column, count in mismatches.items()
        if column != "employer_cost"
    }
    if other_mismatches:
        print(
            "Other CSV/database mismatches were reported but not changed: "
            f"{other_mismatches}"
        )


if __name__ == "__main__":
    main()
