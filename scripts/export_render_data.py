import pandas as pd
from pathlib import Path
from sqlalchemy import text

from app.database import engine

PROJECT_DIR = Path(__file__).resolve().parent.parent
EXPORT_DIR = PROJECT_DIR / "render_export"

TABLES = [
    "journal_entries",
    "journal_lines",
    "chart_of_accounts",
    "payroll_runs",
    "payroll_items",
    "invoices",
    "employees",
]

def main():
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    with engine.connect() as connection:
        for table in TABLES:
            dataframe = pd.read_sql(
                text(f'SELECT * FROM "{table}"'),
                connection,
            )

            output_file = EXPORT_DIR / f"{table}.csv"
            dataframe.to_csv(output_file, index=False)

            print(f"Exported {table}: {len(dataframe)} rows")

    print(f"\nRender database export completed: {EXPORT_DIR}")

if __name__ == "__main__":
    main()
