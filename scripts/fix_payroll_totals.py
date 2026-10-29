import sys
from pathlib import Path
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from sqlalchemy import text
from app.database import engine

official_path = Path("03_Data/csv/payroll_runs.csv")
official = pd.read_csv(official_path, dtype={"run_id": str})

required = {"run_id", "total_employer_contributions", "total_employer_cost"}
if not required.issubset(official.columns):
    raise ValueError(f"Official CSV is missing columns: {required - set(official.columns)}")

if official["run_id"].duplicated().any():
    raise ValueError("Duplicate run_id values found in official payroll CSV.")

updated = 0
missing = []

with engine.begin() as conn:
    for row in official.to_dict(orient="records"):
        result = conn.execute(
            text("""
                UPDATE payroll_runs
                SET total_employer_contributions = :contributions,
                    total_employer_cost = :employer_cost
                WHERE run_id = :run_id
            """),
            {
                "run_id": row["run_id"],
                "contributions": Decimal(str(row["total_employer_contributions"])),
                "employer_cost": Decimal(str(row["total_employer_cost"])),
            },
        )
        if result.rowcount:
            updated += result.rowcount
        else:
            missing.append(row["run_id"])

print(f"Updated payroll runs: {updated}")
print(f"Official run IDs missing from database: {missing}")
