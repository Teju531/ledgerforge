
import pandas as pd
from pathlib import Path

folder = Path("data/csv")

departments = pd.read_csv(folder / "departments.csv")
roles = pd.read_csv(folder / "roles.csv")
employees = pd.read_csv(folder / "employees.csv")
assignments = pd.read_csv(folder / "employee_assignment.csv")


def check_reference(name, source, target):
    source_ids = set(source.dropna())
    target_ids = set(target.dropna())
    missing = source_ids - target_ids

    print(f"{name}: {len(missing)} missing references")

    if missing:
        print("Missing IDs:", sorted(missing)[:10])


check_reference(
    "Roles -> Departments",
    roles["department_id"],
    departments["department_id"],
)

check_reference(
    "Employees -> Departments",
    employees["department_id"],
    departments["department_id"],
)

check_reference(
    "Employees -> Roles",
    employees["role_id"],
    roles["role_id"],
)

check_reference(
    "Employees -> Managers",
    employees["manager_id"],
    employees["employee_id"],
)

check_reference(
    "Assignments -> Employees",
    assignments["employee_id"],
    employees["employee_id"],
)

check_reference(
    "Assignments -> Departments",
    assignments["department_id"],
    departments["department_id"],
)

check_reference(
    "Assignments -> Roles",
    assignments["role_id"],
    roles["role_id"],
)

check_reference(
    "Assignments -> Managers",
    assignments["manager_id"],
    employees["employee_id"],
)
