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

    with SessionLocal() as session:
        for run_id, run_rows in runs.items():
            # The CSV output doesn't contain dates, so derive the period
            # from the corresponding source payroll_items.csv records.
            source_path = PROJECT_DIR / "data" / "csv" / "payroll_items.csv"
            with source_path.open(
                "r", newline="", encoding="utf-8-sig"
            ) as source_file:
                source_rows = csv.DictReader(source_file)
                matching = next(
                    (r for r in source_rows if r["run_id"] == run_id),
                    None,
                )

            if matching is None:
                raise ValueError(
                    f"No source payroll period found for run {run_id}"
                )

            period_start = date.fromisoformat(matching["period_start"])
            period_end = date.fromisoformat(matching["period_end"])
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

            existing_run = session.get(PayrollRun, run_id)
            if existing_run is None:
                existing_run = PayrollRun(
                    run_id=run_id,
                    period_start=period_start,
                    period_end=period_end,
                    status="completed",
                )
                session.add(existing_run)
                session.flush()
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
                existing_item = session.scalar(
                    select(PayrollItem).where(
                        PayrollItem.run_id == run_id,
                        PayrollItem.employee_id == row["employee_id"],
                    )
                )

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

                if existing_item is None:
                    session.add(
                        PayrollItem(
                            run_id=run_id,
                            employee_id=row["employee_id"],
                            **values,
                        )
                    )
                else:
                    for field, value in values.items():
                        setattr(existing_item, field, value)

        session.commit()

    print(f"Imported {len(rows)} calculated payroll rows.")
    print(f"Processed {len(runs)} payroll runs.")


if __name__ == "__main__":
    main()
