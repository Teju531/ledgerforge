import pandas as pd

CSV_PATH = "data/csv/attendance.csv"
MONTH = "2025-04"

df = pd.read_csv(
    CSV_PATH,
    dtype={"employee_id": str, "attendance_date": str},
)

# Keep only April 2025 records.
df = df[df["attendance_date"].str.startswith(MONTH)].copy()

# Use EMP-0002 and the next two employees found in the CSV.
employee_ids = ["EMP-0002"]
employee_ids += [
    employee_id
    for employee_id in df["employee_id"].drop_duplicates()
    if employee_id != "EMP-0002"
][:2]

for employee_id in employee_ids:
    employee_df = df[df["employee_id"] == employee_id]

    present = int((employee_df["status"] == "PRESENT").sum())
    wfh = int((employee_df["status"] == "WFH").sum())

    absent = (
        int((employee_df["status"] == "ABSENT_LOP").sum())
        + 0.5 * int(
            (employee_df["status"] == "HALF_DAY_UNPAID").sum()
        )
    )

    late = int((employee_df["late_flag"] == "Y").sum())

    valid_overtime = employee_df.loc[
        employee_df["data_quality_flag"] != "MISSING_CHECKOUT",
        "overtime_hours",
    ]

    overtime = pd.to_numeric(
        valid_overtime, errors="coerce"
    ).fillna(0).sum()

    print(f"\nEmployee: {employee_id} | Month: {MONTH}")
    print(f"Present days: {present}")
    print(f"WFH days: {wfh}")
    print(f"Absent days: {absent}")
    print(f"Late days: {late}")
    print(f"Overtime hours: {overtime:.2f}")
    print(f"Total attendance records: {len(employee_df)}")
