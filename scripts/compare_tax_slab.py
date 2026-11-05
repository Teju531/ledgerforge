import sys
from pathlib import Path

# Add the LedgerForge project root to Python's import path.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from decimal import Decimal
from datetime import date

from app.database import SessionLocal
from app.services.payroll_input_service import (
    load_payroll_tax_configuration,
    load_statutory_configuration,
    load_payroll_parameters_configuration,
)
from app.services.payroll_calculator import calculate_employee_month


db = SessionLocal()

try:
    financial_year = "FY2026-27"

    row = {
        "run_id": "PR-2026-10",
        "employee_id": "EMP-0002",
        "period_start": date(2026, 10, 1),
        "monthly_fixed_gross": Decimal("159050.00"),
        "basic": Decimal("63620.00"),
        "calendar_days": Decimal("31"),
        "lop_days": Decimal("0.00"),
        "payable_days": Decimal("31.00"),
        "overtime_hours_paid": Decimal("0.00"),
        "variable_pay": Decimal("0.00"),
        "other_deductions": Decimal("0.00"),
        "overtime_eligible": False,
    }

    tax_slabs, tax_parameters = load_payroll_tax_configuration(
        db, financial_year
    )
    statutory_config = load_statutory_configuration(db, financial_year)
    payroll_parameters = load_payroll_parameters_configuration(
        db, financial_year
    )

    result_6 = calculate_employee_month(
        row, tax_slabs, tax_parameters,
        statutory_config, payroll_parameters,
        overtime_eligible=False,
    )

    slabs_5 = [dict(slab) for slab in tax_slabs]

    for slab in slabs_5:
        if Decimal(str(slab["income_from"])) == Decimal("400000"):
            slab["rate_percent"] = Decimal("5")

    result_5 = calculate_employee_month(
        row, slabs_5, tax_parameters,
        statutory_config, payroll_parameters,
        overtime_eligible=False,
    )

    print("EMPLOYEE: EMP-0002")
    print("TDS with 5% slab:", result_5["tds"])
    print("TDS with 6% slab:", result_6["tds"])
    print("Difference:", result_6["tds"] - result_5["tds"])

finally:
    db.close()