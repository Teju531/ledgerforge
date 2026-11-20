\
import csv
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.payroll import PayrollRun, PayrollItem


PROJECT_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = PROJECT_DIR / "output" / "payroll_calculated.csv"


def money(value: str) -> Decimal:
    return Decimal(value or "0").quantize(Decimal("0.01"))


def main() -> None:
    with CSV_PATH.open("r", newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))

    if not rows:
        print("No payroll rows found.")
        return

    # Group calculated results by payroll run.
    runs = defaultdict(list)
    for row in rows:
        runs[row["run_id"]].append(row)

    # The CSV output doesn't contain dates, so derive the period
    # from the corresponding source payroll_items.csv records.
    source_path = PROJECT_DIR / "data" / "csv" / "payroll_items.csv"
    source_periods = {}

    with source_path.open("r", newline="", encoding="utf-8-sig") as source_file:
        for row in csv.DictReader(source_file):
            source_periods.setdefault(
                row["run_id"],
                (row["period_start"], row["period_end"]),
            )

    # Validate all source payroll periods before writing to the database.
    for run_id in runs:
        if run_id not in source_periods:
            raise ValueError(
                f"No source payroll period found for run {run_id}"
            )

    run_ids = list(runs.keys())

    with SessionLocal() as session:
        # Fetch all existing payroll runs in one database query.
        existing_runs = {
            run.run_id: run
            for run in session.scalars(
                select(PayrollRun).where(PayrollRun.run_id.in_(run_ids))
            ).all()
        }

        # Fetch all existing payroll items for these runs in one query.
        existing_items = {
            (item.run_id, item.employee_id): item
            for item in session.scalars(
                select(PayrollItem).where(
                    PayrollItem.run_id.in_(run_ids)
                )
            ).all()
        }

        new_runs = []
        new_items = []

        for run_id, run_rows in runs.items():
            period_start_text, period_end_text = source_periods[run_id]
            period_start = date.fromisoformat(period_start_text)
            period_end = date.fromisoformat(period_end_text)

            employer_contributions = sum(
                (
                    money(row.get("pf_employer", "0"))
                    + money(row.get("esi_employer", "0"))
                    for row in run_rows
                ),
                Decimal("0.00"),
            )

            employer_cost = sum(
                (money(row.get("employer_cost", "0")) for row in run_rows),
                Decimal("0.00"),
            )

            existing_run = existing_runs.get(run_id)

            if existing_run is None:
                existing_run = PayrollRun(
                    run_id=run_id,
                    period_start=period_start,
                    period_end=period_end,
                    status="completed",
                )
                new_runs.append(existing_run)
                existing_runs[run_id] = existing_run
            else:
                if (
                    existing_run.period_start != period_start
                    or existing_run.period_end != period_end
                ):
                    raise ValueError(
                        f"Payroll period mismatch for run {run_id}"
                    )

            existing_run.total_employer_contributions = employer_contributions
            existing_run.total_employer_cost = employer_cost

            for row in run_rows:
                values = {
                    "gross_pay": money(row["gross_pay"]),
                    "earned_fixed_pay": money(row["earned_fixed_pay"]),
                    "overtime_pay": money(row["overtime_pay"]),
                    "variable_pay": money(row["variable_pay"]),
                    "pf_employee": money(row["pf_employee"]),
                    "esi_employee": money(row["esi_employee"]),
                    "professional_tax": money(row["professional_tax"]),
                    "tds": money(row["tds"]),
                    "other_deductions": money(row["other_deductions"]),
                    "total_deductions": money(row["total_deductions"]),
                    "net_pay": money(row["net_pay"]),
                    "pf_employer": money(row.get("pf_employer", "0")),
                    "esi_employer": money(row.get("esi_employer", "0")),
                    "employer_cost": money(row.get("employer_cost", "0")),
                }

                item_key = (run_id, row["employee_id"])
                existing_item = existing_items.get(item_key)

                if existing_item is None:
                    new_items.append(
                        PayrollItem(
                            run_id=run_id,
                            employee_id=row["employee_id"],
                            **values,
                        )
                    )
                else:
                    for field, value in values.items():
                        setattr(existing_item, field, value)

        # Add new payroll runs before their associated payroll items.
        session.add_all(new_runs)
        session.flush()

        # Add all new payroll items together.
        session.add_all(new_items)

        session.commit()

    print(f"Imported {len(rows)} calculated payroll rows.")
    print(f"Processed {len(runs)} payroll runs.")
    print(f"New payroll items inserted: {len(new_items)}")
    print(f"Existing payroll items updated: {len(rows) - len(new_items)}")


if __name__ == "__main__":
    main()
