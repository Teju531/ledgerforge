'''Combines all payroll calculations for an employee for a given month,
 including gross pay, deductions, and net pay.'''
from decimal import Decimal
from app.services.payroll_service import (
    money,
    calculate_earned_fixed_pay,
    calculate_overtime_pay,
    calculate_pf,
    calculate_esi,
    calculate_professional_tax,
    calculate_income_tax,
    calculate_variable_pay_tax,
)

# Standard zero value for Decimal math
ZERO = Decimal("0.00")


def D(value) -> Decimal:
    """Safely convert any input value to Decimal.

    If the value is empty, None, or 'nan', it safely returns 0.00 instead of crashing.
    """
    if value is None or str(value).strip().lower() in ("", "nan", "none"):
        return ZERO
    return Decimal(str(value))


def calculate_employee_month(
    row: dict,
    tax_slabs: list[dict],
    tax_parameters: dict,
    statutory_config: dict,
    payroll_parameters: dict,
    overtime_eligible: bool = False,
) -> dict:
    """Calculate the complete monthly payroll (gross, taxes, deductions, and net pay) for one employee."""

    # Extract and sanitize employee salary details from the input record
    fixed_gross = D(row["monthly_fixed_gross"])
    lop_days = D(row["lop_days"])
    calendar_days = int(D(row["calendar_days"]))
    basic = D(row["basic"])
    overtime_hours = D(row.get("overtime_hours_paid", 0))
    variable_pay = D(row.get("variable_pay", 0))
    other_deductions = D(row.get("other_deductions", 0))

    # 1. Calculate fixed salary earned after deducting unpaid leaves (Loss of Pay)
    payable_days = D(
    row.get("payable_days", calendar_days - lop_days)
)
    if calendar_days <= 0:
        raise ValueError("calendar_days must be greater than zero")

    if payable_days < 0 or payable_days > calendar_days:
        raise ValueError("payable_days must be between zero and calendar_days")

    earned_fixed_pay = money(
    fixed_gross * payable_days / Decimal(calendar_days)
)

    # 2. Add overtime pay only if the employee's role is eligible for it
    overtime_pay = (
        calculate_overtime_pay(
    fixed_gross,
    overtime_hours,
    working_hours_per_month=payroll_parameters["WORKING_HOURS_PER_MONTH"],
    multiplier=payroll_parameters["OT_MULTIPLIER"],
    monthly_cap_hours=payroll_parameters["OT_MONTHLY_CAP_HOURS"],
)
        if overtime_eligible
        else ZERO
    )

    # 3. Calculate total gross pay (earned base salary + overtime + incentives/bonus)
    gross_pay = money(earned_fixed_pay + overtime_pay + variable_pay)

    pf_config = statutory_config["PF"]

    # 4. Calculate Provident Fund (PF): 12% employee deduction & 12% employer contribution
    pf_employee, pf_employer = calculate_pf(
    basic,
    employee_rate=pf_config["employee_rate"],
    employer_rate=pf_config["employer_rate"],
    wage_ceiling=pf_config["wage_ceiling"],
)

    # 5. Calculate ESI (Health Insurance): 0.75% employee deduction & 3.25% employer share
    esi_config = statutory_config["ESI"]
    # (Only applies if fixed gross is within the ₹21,000 statutory limit)
    esi_employee, esi_employer = calculate_esi(
    fixed_gross,
    gross_pay,
    employee_rate=esi_config["employee_rate"],
    employer_rate=esi_config["employer_rate"],
    wage_limit=esi_config["wage_limit"],
)

    # 6. Calculate state Professional Tax (PT) based on total monthly gross earnings
    professional_tax = calculate_professional_tax(
    gross_pay,
    threshold=payroll_parameters["PT_GROSS_THRESHOLD"],
    monthly_tax=payroll_parameters["PT_MONTHLY"],
)

    # 7. Identify the Indian Financial Year (Apr-Mar) from the pay period date
    # Example: 2026-04 -> FY2026-27 | 2026-02 -> FY2025-26
    period_start = str(row["period_start"])
    financial_year = (
        f"FY{period_start[:4]}-{str(int(period_start[:4]) + 1)[-2:]}"
        if int(period_start[5:7]) >= 4
        else f"FY{int(period_start[:4]) - 1}-{period_start[:4][2:]}"
    )
    # Filter tax slabs that match this specific financial year
    applicable_slabs = [
        slab for slab in tax_slabs
        if slab["financial_year"] == financial_year
    ]

    # 8. Calculate projected annual income tax and monthly TDS deduction
    annual_fixed_gross = earned_fixed_pay * Decimal("12")
    annual_taxable_base = annual_fixed_gross

    # Read tax configuration parameters (with default values for standard deduction, rebate, and cess)
    standard_deduction = D(
        tax_parameters.get("standard_deduction", 75000)
    )
    rebate_threshold = D(
        tax_parameters.get("rebate_threshold_taxable", 1200000)
    )
    cess_percent = D(
        tax_parameters.get("health_education_cess_percent", 4)
    )

    # Calculate regular monthly TDS on recurring salary
    regular_tds = calculate_income_tax(
        annual_taxable_base,
        applicable_slabs,
        standard_deduction,
        rebate_threshold,
        cess_percent,
    )

   
    # Calculate the tax on annual fixed salary, excluding variable pay.
    regular_tds = calculate_income_tax(
        annual_taxable_base,
        applicable_slabs,
        standard_deduction,
        rebate_threshold,
        cess_percent,
    )

    # Calculate monthly tax again after including variable pay.
    annual_gross_with_variable = annual_taxable_base + variable_pay

    monthly_tds_with_variable = calculate_income_tax(
        annual_gross_with_variable,
        applicable_slabs,
        standard_deduction,
        rebate_threshold,
        cess_percent,
    )

    # Variable-pay tax is the increase in annual tax, not simply
    # variable pay multiplied by the employee's highest slab rate.
    # calculate_income_tax returns annual tax divided by 12,
    # so multiply the monthly difference by 12.
    variable_tds = money(
        max(
            monthly_tds_with_variable - regular_tds,
            ZERO,
        ) * Decimal("12")
    )

    # Total TDS = regular monthly TDS + additional tax on variable pay.
    tds = money(regular_tds + variable_tds)


    # 9. Compute final totals:
    # Total deductions = PF + ESI + Professional Tax + Income Tax (TDS) + other deductions
    total_deductions = money(
        pf_employee + esi_employee + professional_tax
        + tds + other_deductions
    )
    # Net in-hand pay transferred to the employee's bank account
    net_pay = money(gross_pay - total_deductions)
    # Total CTC cost to the company (Gross pay + Employer PF + Employer ESI)
    employer_cost = money(gross_pay + pf_employer + esi_employer)

    # Return the complete payslip breakdown
    return {
        "run_id": row["run_id"],
        "employee_id": row["employee_id"],
        "gross_pay": gross_pay,
        "total_deductions": total_deductions,
        "net_pay": net_pay,
        "earned_fixed_pay": earned_fixed_pay,
        "overtime_pay": overtime_pay,
        "variable_pay": money(variable_pay),
        "pf_employee": pf_employee,
        "esi_employee": esi_employee,
        "professional_tax": professional_tax,
        "tds": tds,
        "other_deductions": money(other_deductions),
        "pf_employer": pf_employer,
        "esi_employer": esi_employer,
        "employer_cost": employer_cost,
    }