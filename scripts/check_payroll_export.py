import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.database import SessionLocal

EXPORT = ROOT / "output" / "payroll_calculated.csv"

def main():
    payroll = pd.read_csv(EXPORT)

    if len(payroll) != 7340:
        raise ValueError(f"Expected 7340 rows, found {len(payroll)}")

    payroll["employer_cost"] = pd.to_numeric(
        payroll["employer_cost"], errors="raise"
    )

    export_totals = (
        payroll.groupby("run_id")["employer_cost"]
        .sum()
        .reset_index(name="export_employer_cost")
    )

    sql = text("""
        SELECT
            je.source_id AS run_id,
            SUM(jl.debit) AS ledger_expense_debits
        FROM journal_entries je
        JOIN journal_lines jl ON jl.entry_id = je.entry_id
        WHERE je.source_type = 'PAYROLL_RUN'
          AND jl.account_code IN ('5001', '5002', '5003', '5004', '5005')
        GROUP BY je.source_id
    """)

    db = SessionLocal()
    try:
        rows = db.execute(sql).mappings().all()
        ledger_totals = pd.DataFrame(rows)
    finally:
        db.close()

    export_totals["run_id"] = export_totals["run_id"].astype(str)
    ledger_totals["run_id"] = ledger_totals["run_id"].astype(str)

    result = export_totals.merge(
        ledger_totals,
        on="run_id",
        how="left",
        validate="one_to_one",
    )

    result["ledger_expense_debits"] = pd.to_numeric(
        result["ledger_expense_debits"], errors="coerce"
    )
    result["difference"] = (
        result["export_employer_cost"] - result["ledger_expense_debits"]
    ).abs()

    print(result.to_string(index=False))

    passed = result["difference"].notna() & (result["difference"] < 0.01)

    print("\nCHECK 2 SUMMARY")
    print(f"Export rows: {len(payroll)}")
    print(f"Payroll runs checked: {len(result)}")
    print(f"Passed: {passed.sum()}")
    print(f"Failed: {(~passed).sum()}")

    if len(result) != 18 or not passed.all():
        raise SystemExit("CHECK 2 FAILED")

    print("CHECK 2 PASSED")



if __name__ == "__main__":
    main()

        