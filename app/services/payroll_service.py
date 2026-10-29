'''
This module contains functions to calculate various payroll components for employees,
like gross pay, deductions, and net pay, based on their salary details and applicable tax rules.
It provides a single entry point to compute the complete monthly payroll for an employee.'''
from decimal import Decimal, ROUND_HALF_UP

# Set rounding to 2 decimal places (rupees and paise)
MONEY_PLACES = Decimal("0.01")
ZERO = Decimal("0.00")


def money(value: Decimal | str | int | float) -> Decimal:
    """Round any number to 2 decimal places to avoid standard computer rounding errors."""
    return Decimal(str(value)).quantize(
        MONEY_PLACES,
        rounding=ROUND_HALF_UP,  # Standard rounding: .005 and above rounds up
    )


def percentage(amount: Decimal, rate_percent: Decimal) -> Decimal:
    """Calculate a percentage (like 12% for PF) and round to the nearest paisa."""
    # Formula: amount * (rate / 100)
    return money(amount * rate_percent / Decimal("100"))


def calculate_lop(
    monthly_fixed_gross: Decimal,
    lop_days: Decimal,
    calendar_days: int,
) -> Decimal:
    """Calculate how much salary to deduct for unpaid leave (Loss of Pay)."""
    # Check for invalid inputs
    if calendar_days <= 0:
        raise ValueError("calendar_days must be greater than zero")

    if lop_days < 0 or lop_days > calendar_days:
        raise ValueError("lop_days must be between zero and calendar_days")

    # Step 1: Find 1 day's pay (gross / total days in the month)
    # Step 2: Multiply by days absent
    deduction = monthly_fixed_gross * lop_days / Decimal(calendar_days)
    return money(deduction)


def calculate_earned_fixed_pay(
    monthly_fixed_gross: Decimal,
    lop_days: Decimal,
    calendar_days: int,
) -> Decimal:
    """Calculate salary to pay after subtracting unpaid leave."""
    # Get the deduction amount
    deduction = calculate_lop(monthly_fixed_gross, lop_days, calendar_days)

    # Pay = Full Gross - Loss of Pay
    return money(monthly_fixed_gross - deduction)


def calculate_overtime_pay(
    monthly_fixed_gross: Decimal,
    overtime_hours: Decimal,
    working_hours_per_month: Decimal = Decimal("208"),  # 26 days * 8 hours
    multiplier: Decimal = Decimal("2"),                 # Double pay for overtime
    monthly_cap_hours: Decimal = Decimal("50"),         # Maximum allowed overtime hours
) -> Decimal:
    """Calculate overtime pay with a 2x rate and a maximum hour limit."""
    # Basic input checks
    if overtime_hours < 0:
        raise ValueError("overtime_hours cannot be negative")

    if working_hours_per_month <= 0:
        raise ValueError("working_hours_per_month must be greater than zero")

    # Limit overtime hours to the monthly maximum (50 hours)
    paid_hours = min(overtime_hours, monthly_cap_hours)

    # Calculate the normal pay per hour
    hourly_rate = monthly_fixed_gross / working_hours_per_month

    # Final pay = normal hourly rate * hours worked * 2 (double pay)
    return money(hourly_rate * paid_hours * multiplier)


def calculate_pf(
    basic: Decimal,
    employee_rate: Decimal = Decimal("12"),       # Standard employee share (12%)
    employer_rate: Decimal = Decimal("12"),       # Standard employer share (12%)
    wage_ceiling: Decimal = Decimal("15000"),     # Statutory PF wage cap (₹15,000)
) -> tuple[Decimal, Decimal]:
    """Calculate monthly Provident Fund (PF) contributions for employee and employer."""
    # Ensure inputs are not negative numbers
    if basic < 0:
        raise ValueError("basic cannot be negative")

    if employee_rate < 0 or employer_rate < 0:
        raise ValueError("PF rates cannot be negative")

    if wage_ceiling < 0:
        raise ValueError("wage_ceiling cannot be negative")

    # Step 1: Cap the salary at ₹15,000 (if basic is higher, PF is only calculated on ₹15,000)
    pf_wage = min(basic, wage_ceiling)

    # Step 2: Calculate 12% deduction from the employee's salary
    employee_pf = percentage(pf_wage, employee_rate)

    # Step 3: Calculate the matching 12% contribution paid by the employer
    employer_pf = percentage(pf_wage, employer_rate)

    # Return both amounts as a pair: (employee_deduction, employer_contribution)
    return employee_pf, employer_pf


def calculate_esi(
    monthly_fixed_gross: Decimal,
    gross_pay: Decimal,
    employee_rate: Decimal = Decimal("0.75"),   # Employee share: 0.75%
    employer_rate: Decimal = Decimal("3.25"),   # Employer share: 3.25%
    wage_limit: Decimal = Decimal("21000"),     # Statutory gross limit: ₹21,000/month
) -> tuple[Decimal, Decimal]:
    """Calculate Employee State Insurance (ESI) contributions for employee and employer."""
    # Ensure no input values are negative
    if monthly_fixed_gross < 0 or gross_pay < 0:
        raise ValueError("Salary amounts cannot be negative")

    if employee_rate < 0 or employer_rate < 0:
        raise ValueError("ESI rates cannot be negative")

    if wage_limit < 0:
        raise ValueError("wage_limit cannot be negative")

    # Step 1: Check eligibility.
    # If fixed gross exceeds ₹21,000, the employee is exempt from ESI (returns 0.00, 0.00).
    if monthly_fixed_gross > wage_limit:
        return Decimal("0.00"), Decimal("0.00")

    # Step 2: Deduct 0.75% from the actual earned gross pay for the employee
    employee_esi = percentage(gross_pay, employee_rate)

    # Step 3: Calculate 3.25% contribution on the earned gross pay from the employer
    employer_esi = percentage(gross_pay, employer_rate)

    # Return as a pair: (employee_deduction, employer_contribution)
    return employee_esi, employer_esi


def calculate_professional_tax(
    monthly_gross: Decimal,
    threshold: Decimal = Decimal("25000"),  # Minimum monthly salary for PT deduction (₹25,000)
    monthly_tax: Decimal = Decimal("200"),   # Standard state PT slab deduction (₹200/month)
) -> Decimal:
    """Calculate the state Professional Tax (PT) deducted from monthly gross salary."""
    # Ensure no input amounts are negative
    if monthly_gross < 0:
        raise ValueError("monthly_gross cannot be negative")

    if threshold < 0 or monthly_tax < 0:
        raise ValueError("Threshold and tax cannot be negative")

    # Step 1: If gross earnings cross the slab threshold, deduct the flat monthly tax
    if monthly_gross >= threshold:
        return money(monthly_tax)

    # Step 2: If earnings are below the threshold, no professional tax applies
    return Decimal("0.00")


def calculate_income_tax(
    annual_gross: Decimal,
    tax_slabs: list[dict],
    standard_deduction: Decimal = Decimal("75000"),
    rebate_threshold: Decimal = Decimal("1200000"),
    cess_percent: Decimal = Decimal("4"),
) -> Decimal:
    """Calculate monthly tax from projected annual salary."""
    annual_tax = _calculate_annual_income_tax(
        annual_gross,
        tax_slabs,
        standard_deduction,
        rebate_threshold,
        cess_percent,
    )
    return money(annual_tax / Decimal("12"))


def _calculate_annual_income_tax(
    annual_gross: Decimal,
    tax_slabs: list[dict],
    standard_deduction: Decimal = Decimal("75000"),
    rebate_threshold: Decimal = Decimal("1200000"),
    cess_percent: Decimal = Decimal("4"),
) -> Decimal:
    """Calculate annual tax before converting it to a monthly TDS amount."""
    if annual_gross < 0:
        raise ValueError("annual_gross cannot be negative")

    if standard_deduction < 0 or rebate_threshold < 0:
        raise ValueError("Deduction and rebate threshold cannot be negative")

    if cess_percent < 0:
        raise ValueError("cess_percent cannot be negative")

    if not tax_slabs:
        raise ValueError("tax_slabs cannot be empty")

    taxable_income = max(
        annual_gross - standard_deduction,
        Decimal("0"),
    )

    annual_tax = Decimal("0")

    for slab in sorted(
        tax_slabs,
        key=lambda item: Decimal(str(item["income_from"])),
    ):
        lower = Decimal(str(slab["income_from"]))
        rate = Decimal(str(slab["rate_percent"]))
        upper_value = slab.get("income_to")
        if upper_value is None or str(upper_value).strip().lower() in {
            "", "nan", "none"
        }:
            upper = None
        else:
            upper = Decimal(str(upper_value))

        if lower < 0 or rate < 0:
            raise ValueError("Tax slab thresholds and rates cannot be negative")

        if upper is not None and upper <= lower:
            raise ValueError("Tax slab upper limit must exceed lower limit")

        if taxable_income <= lower:
            continue

        slab_income = (
            taxable_income - lower
            if upper is None
            else min(taxable_income, upper) - lower
        )

        if slab_income > 0:
            annual_tax += slab_income * rate / Decimal("100")

    # Sample project rule: rebate up to ₹12 lakh taxable income.
    if taxable_income <= rebate_threshold:
        annual_tax = Decimal("0")
    else:
        # Marginal relief: tax before cess cannot exceed income above the threshold.
        excess_income = taxable_income - rebate_threshold
        annual_tax = min(annual_tax, excess_income)

    # Keep full precision through cess and annual-to-monthly proration.
    return (
        annual_tax * (Decimal("100") + cess_percent)
        / Decimal("100")
    )

def calculate_variable_pay_tax(
    variable_pay: Decimal,
    marginal_rate_percent: Decimal,          # Employee's current highest tax slab rate (e.g., 20% or 30%)
    cess_percent: Decimal = Decimal("4"),    # Standard Health & Education Cess (4%)
) -> Decimal:
    """Calculate extra TDS to deduct when paying out bonuses or incentives."""
    # Ensure payout amount and tax percentages are not negative
    if variable_pay < 0:
        raise ValueError("variable_pay cannot be negative")

    if marginal_rate_percent < 0 or cess_percent < 0:
        raise ValueError("Tax rates cannot be negative")

    # Step 1: Calculate the base tax using the employee's top tax bracket rate
    # (Since bonuses are added on top of annual salary, they are taxed at the highest bracket reached)
    tax = percentage(variable_pay, marginal_rate_percent)

    # Step 2: Add 4% cess on top of the base tax and round to the nearest paisa
    # Formula: tax * 1.04
    return money(
        tax * (Decimal("100") + cess_percent) / Decimal("100")
    )
