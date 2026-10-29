from decimal import Decimal

from app.services.payroll_service import (
    money,
    percentage,
    calculate_lop,
    calculate_earned_fixed_pay,
    calculate_overtime_pay,
    calculate_pf,
    calculate_esi,
    calculate_professional_tax,
    calculate_income_tax
)


def test_money_avoids_float_precision_errors():
    """Verify that adding money values avoids standard computer math bugs.

    Normal floats make 0.1 + 0.2 equal 0.30000000000000004.
    This test ensures our helper correctly produces exactly 0.30.
    """
    assert money("0.1") + money("0.2") == Decimal("0.30")


def test_percentage_rounds_to_paise():
    """Verify that percentage calculations (like PF or ESI) round to 2 decimal places.

    12% of 1,000 should give exactly 120.00.
    """
    assert percentage(Decimal("1000"), Decimal("12")) == Decimal("120.00")


def test_calculate_lop():
    """Verify salary deduction for half a day of unpaid leave (Loss of Pay).

    For a salary of 24,041 in a 30-day month, half a day's pay
    equals (24,041 * 0.5) / 30 = 400.6833..., which rounds to 400.68.
    """
    assert calculate_lop(
        Decimal("24041"),
        Decimal("0.5"),
        30,
    ) == Decimal("400.68")


def test_calculate_earned_fixed_pay():
    """Verify that final pay equals gross salary minus unpaid leave.

    Starting salary: 24,041.00
    LOP deduction:     -400.68
    --------------------------
    Payable amount:  23,640.32
    """
    assert calculate_earned_fixed_pay(
        Decimal("24041"),
        Decimal("0.5"),
        30,
    ) == Decimal("23640.32")


def test_calculate_overtime_pay():
    """Verify overtime pay for 1.5 extra hours worked at double pay (2x rate).

    Hourly rate: 24,041 / 208 hours = ~115.5817
    1.5 hours at double pay: 115.5817 * 1.5 * 2 = 346.745..., which rounds up to 346.75.
    """
    assert calculate_overtime_pay(
        Decimal("24041"),
        Decimal("1.5"),
    ) == Decimal("346.75")


def test_overtime_is_capped_at_50_hours():
    """Verify that working over 50 hours of overtime does not increase pay.

    Any hours above the 50-hour monthly limit should be ignored,
    meaning 60 hours must pay the exact same amount as 50 hours.
    """
    # Calculate payout for 60 logged hours (exceeds cap)
    capped = calculate_overtime_pay(
        Decimal("24041"),
        Decimal("60"),
    )

    # Calculate payout for the maximum allowed 50 hours
    maximum = calculate_overtime_pay(
        Decimal("24041"),
        Decimal("50"),
    )

    # Both payouts must be identical
    assert capped == maximum

def test_pf_is_capped_at_wage_ceiling():
    """Verify PF calculation when basic salary is above the ₹15,000 ceiling.

    Basic pay is ₹20,000, but PF must only be calculated on the capped ₹15,000 limit.
    Both employee and employer contributions should be:
    12% of ₹15,000 = ₹1,800.00 each.
    """
    employee_pf, employer_pf = calculate_pf(
        basic=Decimal("20000"),
    )

    # Check that both shares do not exceed the statutory cap
    assert employee_pf == Decimal("1800.00")
    assert employer_pf == Decimal("1800.00")


def test_pf_below_wage_ceiling():
    """Verify PF calculation when basic salary is below the ₹15,000 ceiling.

    Basic pay is ₹10,000 (no cap applied).
    Both employee and employer contributions should be calculated on the actual ₹10,000:
    12% of ₹10,000 = ₹1,200.00 each.
    """
    employee_pf, employer_pf = calculate_pf(
        basic=Decimal("10000"),
    )

    # Check that both shares equal 12% of the actual basic pay
    assert employee_pf == Decimal("1200.00")
    assert employer_pf == Decimal("1200.00")

def test_esi_applies_below_wage_limit():
    employee_esi, employer_esi = calculate_esi(
        monthly_fixed_gross=Decimal("20000"),
        gross_pay=Decimal("20000"),
    )

    assert employee_esi == Decimal("150.00")
    assert employer_esi == Decimal("650.00")


def test_esi_does_not_apply_above_wage_limit():
    employee_esi, employer_esi = calculate_esi(
        monthly_fixed_gross=Decimal("25000"),
        gross_pay=Decimal("30000"),
    )

    assert employee_esi == Decimal("0.00")
    assert employer_esi == Decimal("0.00")

def test_professional_tax_applies_at_threshold():
    assert calculate_professional_tax(
        Decimal("25000")
    ) == Decimal("200.00")


def test_professional_tax_not_applied_below_threshold():
    assert calculate_professional_tax(
        Decimal("24999.99")
    ) == Decimal("0.00")


def test_income_tax_zero_below_rebate_threshold():
    slabs = [
        {"income_from": "0", "income_to": "400000", "rate_percent": "0"},
        {"income_from": "400000", "income_to": "800000", "rate_percent": "5"},
        {"income_from": "800000", "income_to": "1200000", "rate_percent": "10"},
        {"income_from": "1200000", "income_to": None, "rate_percent": "15"},
    ]

    result = calculate_income_tax(
        annual_gross=Decimal("1000000"),
        tax_slabs=slabs,
    )

    assert result == Decimal("0.00")


def test_income_tax_calculates_progressive_slabs():
    slabs = [
        {"income_from": "0", "income_to": "400000", "rate_percent": "0"},
        {"income_from": "400000", "income_to": "800000", "rate_percent": "5"},
        {"income_from": "800000", "income_to": "1200000", "rate_percent": "10"},
        {"income_from": "1200000", "income_to": None, "rate_percent": "15"},
    ]

    result = calculate_income_tax(
        annual_gross=Decimal("1500000"),
        tax_slabs=slabs,
    )

    # Taxable income = 15,00,000 - 75,000 = 14,25,000
    # Slab tax = 20,000 + 40,000 + 33,750 = 93,750
    # Cess = 3,750; annual tax = 97,500
    # Monthly TDS = 97,500 / 12 = 8,125
    assert result == Decimal("8125.00")


def test_lop_uses_real_payroll_reference_row():
    monthly_fixed_gross = Decimal("24041")
    lop_days = Decimal("0.5")
    calendar_days = 30
    expected_earned_fixed_pay = Decimal("23640.32")

    result = calculate_earned_fixed_pay(
        monthly_fixed_gross,
        lop_days,
        calendar_days,
    )

    assert result == expected_earned_fixed_pay


def test_overtime_matches_real_payroll_reference_row():
    result = calculate_overtime_pay(
        monthly_fixed_gross=Decimal("24041"),
        overtime_hours=Decimal("1.5"),
    )

    assert result == Decimal("346.75")


def test_pf_matches_real_payroll_reference_row():
    employee_pf, employer_pf = calculate_pf(
        basic=Decimal("9455.73"),
    )

    assert employee_pf == Decimal("1134.69")
    assert employer_pf == Decimal("1134.69")



def test_esi_matches_real_payroll_reference_row():
    employee_esi, employer_esi = calculate_esi(
        monthly_fixed_gross=Decimal("19383"),
        gross_pay=Decimal("31527.20"),
    )

    assert employee_esi == Decimal("236.45")
    assert employer_esi == Decimal("1024.63")


def test_professional_tax_matches_real_payroll_reference_row():
    result = calculate_professional_tax(
        monthly_gross=Decimal("36969.21"),
    )

    assert result == Decimal("200.00")

