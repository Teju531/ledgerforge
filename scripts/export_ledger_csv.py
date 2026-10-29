import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from sqlalchemy import inspect
from app.database import engine

output_dir = Path(__file__).resolve().parent.parent / "data" / "ledger_export"
output_dir.mkdir(parents=True, exist_ok=True)

required_tables = [
    "chart_of_accounts",
    "journal_entries",
    "journal_lines",
    "payroll_runs",
    "payroll_items",
    "employees",
    "clients",
    "invoices",
    "invoice_items",
    "invoice_payments",
]

available = set(inspect(engine).get_table_names())
missing = [table for table in required_tables if table not in available]

if missing:
    raise RuntimeError(f"Missing database tables: {missing}")

for table in required_tables:
    df = pd.read_sql_table(table, con=engine)

    if table == "invoices":
        df["balance_due"] = (
            df["total_amount"] - df["amount_paid"]
        )
        output_name = "db_invoices.csv"
    else:
        output_name = f"{table}.csv"

    # Match the validator's expected payroll fields.
    if table == "employees" and "exit_date" not in df.columns:
        df["exit_date"] = pd.NA

    if table == "payroll_items" and "period_start" not in df.columns:
        runs = pd.read_sql_table("payroll_runs", con=engine)
        df = df.merge(
            runs[["run_id", "period_start"]],
            on="run_id",
            how="left",
            validate="many_to_one",
        )

    path = output_dir / output_name
    df.to_csv(path, index=False)
    print(f"Exported {table}: {len(df)} rows -> {path}")

print("Database export completed.")