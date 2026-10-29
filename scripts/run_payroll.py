import sys
from pathlib import Path
from decimal import Decimal

import pandas as pd

# Find the project root directory (two levels up from this script file)
ROOT = Path(__file__).resolve().parents[1]
# Add project root to Python path so internal modules like 'app' can be imported
sys.path.insert(0, str(ROOT))

# Import the employee monthly calculation engine
from app.services.payroll_calculator import calculate_employee_month

# Define input and output file paths
DATA = ROOT / "data" / "csv"
OUTPUT = ROOT / "output" / "payroll_calculated.csv"


def main():
    """Read input CSV files, calculate monthly payroll for every employee, and save results."""
    # 1. Load all required data tables from CSV files
    payroll = pd.read_csv(DATA / "payroll_items.csv")
    roles = pd.read_csv(DATA / "roles.csv")
    employees = pd.read_csv(DATA / "employees.csv")
    # Convert tax slabs table into a list of row dictionaries
    tax_slabs = pd.read_csv(DATA / "tax_slabs.csv").to_dict("records")
    # Load tax configuration rules (standard deduction, rebate, cess) into a key-value dictionary
    parameters_df = pd.read_csv(DATA / "tax_parameters.csv")
    parameters = dict(zip(parameters_df["parameter"], parameters_df["value"]))

    # 2. Build a set of role IDs that are marked as overtime-eligible ('Y')
    overtime_roles = set(
        roles.loc[
            roles["overtime_eligible"].astype(str).str.upper().eq("Y"),
            "role_id",
        ]
    )
    employee_rules = employees.set_index("employee_id")[[
        "pf_applicable",
        "esi_applicable",
        "employment_type",
    ]].to_dict("index")

    results = []

    # 4. Loop through every employee payroll record and calculate monthly pay
    for _, row in payroll.iterrows():
        record = row.to_dict()
        # Role assignments can change between payroll periods. Use the role
        # recorded on this payroll row rather than a single employee lookup.
        role_id = record.get("role_id", "")
        employee_rule = employee_rules.get(record["employee_id"], {})
        pf_eligible = str(employee_rule.get("pf_applicable", "Y")).upper() == "Y"
        esi_eligible = (
            str(employee_rule.get("esi_applicable", "Y")).upper() == "Y"
            or str(employee_rule.get("employment_type", "")).strip().lower()
            == "permanent"
        )

        # Run the full payroll calculation engine for this employee record
        result = calculate_employee_month(
            record,
            tax_slabs=tax_slabs,
            tax_parameters=parameters,
            overtime_eligible=role_id in overtime_roles,  # True only if employee role allows OT
            pf_eligible=pf_eligible,
            esi_eligible=esi_eligible,
        )

        # Store the primary payroll totals
        results.append({
            "run_id": record["run_id"],
            "employee_id": record["employee_id"],
            "gross_pay": result["gross_pay"],
            "total_deductions": result["total_deductions"],
            "net_pay": result["net_pay"],
            "earned_fixed_pay": result["earned_fixed_pay"],
            "overtime_pay": result["overtime_pay"],
            "variable_pay": result["variable_pay"],
            "pf_employee": result["pf_employee"],
            "esi_employee": result["esi_employee"],
            "professional_tax": result["professional_tax"],
            "tds": result["tds"],
            "other_deductions": result["other_deductions"],
            "pf_employer": result["pf_employer"],
            "esi_employer": result["esi_employer"],
            "employer_cost": result["employer_cost"],
        })

    # 5. Ensure the output folder exists before saving
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    # Convert results into a DataFrame and write out to CSV
    pd.DataFrame(results).to_csv(OUTPUT, index=False)

    # Print summary status to console
    print(f"Processed rows: {len(results)}")
    print(f"Saved output: {OUTPUT}")


if __name__ == "__main__":
    main()
