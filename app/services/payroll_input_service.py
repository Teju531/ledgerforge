from collections import defaultdict
from datetime import date
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.attendance import Attendance
from app.models.salary_structure import SalaryStructure
from app.models.tax_slab import TaxSlab
from app.models.tax_parameter import TaxParameter

from app.services.payroll_calculator import calculate_employee_month
from app.models.statutory_rate import StatutoryRate
from app.models.payroll_parameter import PayrollParameter

ZERO = Decimal("0.00")


def get_monthly_attendance_summary(
    db: Session,
    period_start: date,
    period_end: date,
) -> dict[str, dict[str, Decimal]]:
    """
    Return monthly Loss of Pay (LOP) days and overtime hours
    for each employee within a date range.
    """

    statement = select(
        Attendance.employee_id,
        Attendance.status,
        Attendance.overtime_hours,
    ).where(
        Attendance.attendance_date >= period_start,
        Attendance.attendance_date <= period_end,
    )

    records = db.execute(statement).all()

    summaries = defaultdict(
        lambda: {
            "lop_days": ZERO,
            "overtime_hours_paid": ZERO,
        }
    )

    lop_rules = {
        "ABSENT_LOP": Decimal("1.00"),
        "UNPAID_LEAVE": Decimal("1.00"),
        "HALF_DAY_UNPAID": Decimal("0.50"),
    }

    for employee_id, status, overtime_hours in records:
        summary = summaries[employee_id]

        summary["lop_days"] += lop_rules.get(
            status,
            ZERO,
        )

        if overtime_hours is not None:
            hours = Decimal(str(overtime_hours))

            if hours.is_finite() and hours > ZERO:
                summary["overtime_hours_paid"] += hours

    for summary in summaries.values():
        summary["lop_days"] = summary["lop_days"].quantize(
            Decimal("0.01")
        )

        summary["overtime_hours_paid"] = summary[
            "overtime_hours_paid"
        ].quantize(Decimal("0.01"))

    return dict(summaries)


def get_monthly_salary_summary(
    db: Session,
    period_start: date,
    period_end: date,
) -> dict[str, dict[str, Decimal]]:
    """
    Return effective fixed salary components
    (fixed gross, basic, variable) for each employee.
    """

    statement = select(SalaryStructure).where(
        SalaryStructure.effective_from <= period_end,
        (
            SalaryStructure.effective_to.is_(None)
        ) | (
            SalaryStructure.effective_to >= period_start
        ),
        SalaryStructure.component_type == "EARNING",
    )

    records = db.scalars(statement).all()

    latest_records = {}

    for record in records:
        key = (record.employee_id, record.component_name)
        existing = latest_records.get(key)

        if (
            existing is None
            or record.effective_from > existing.effective_from
        ):
            latest_records[key] = record

    summaries = defaultdict(
        lambda: {
            "monthly_fixed_gross": ZERO,
            "basic": ZERO,
            "variable_pay": ZERO,
        }
    )

    for record in latest_records.values():
        amount = Decimal(str(record.monthly_amount)).quantize(
            Decimal("0.01"),
            rounding=__import__("decimal").ROUND_HALF_UP,
        )

        summary = summaries[record.employee_id]

        summary["monthly_fixed_gross"] += amount

        if record.component_name.strip().lower() == "basic salary":
            summary["basic"] += amount

    for summary in summaries.values():
        for key in summary:
            summary[key] = summary[key].quantize(
                Decimal("0.01")
            )

    return dict(summaries)


def build_monthly_payroll_inputs(
    db: Session,
    run_id: str,
    period_start: date,
    period_end: date,
    overtime_eligible_employee_ids: set[str] | None = None,
    variable_pay_by_employee: dict[str, Decimal] | None = None,
    other_deductions_by_employee: dict[str, Decimal] | None = None,
) -> list[dict]:
    """
    Combine salary structure and attendance summaries
    into structured input records for payroll calculation.
    """

    if period_end < period_start:
        raise ValueError("Payroll period end cannot be before start.")

    attendance = get_monthly_attendance_summary(
        db,
        period_start,
        period_end,
    )

    salaries = get_monthly_salary_summary(
        db,
        period_start,
        period_end,
    )

    calendar_days = Decimal(
        (period_end - period_start).days + 1
    )

    overtime_eligible_employee_ids = (
        overtime_eligible_employee_ids or set()
    )

    variable_pay_by_employee = variable_pay_by_employee or {}
    other_deductions_by_employee = other_deductions_by_employee or {}

    payroll_inputs = []

    for employee_id, salary in salaries.items():
        attendance_data = attendance.get(
            employee_id,
            {
                "lop_days": ZERO,
                "overtime_hours_paid": ZERO,
            },
        )

        lop_days = attendance_data["lop_days"]
        payable_days = calendar_days - lop_days

        if payable_days < ZERO:
            raise ValueError(
                f"LOP exceeds payroll period for employee {employee_id}"
            )

        payroll_inputs.append({
            "run_id": run_id,
            "employee_id": employee_id,
            "period_start": period_start,
            "monthly_fixed_gross": salary["monthly_fixed_gross"],
            "basic": salary["basic"],
            "calendar_days": calendar_days,
            "lop_days": lop_days,
            "payable_days": payable_days,
            "overtime_hours_paid": attendance_data[
                "overtime_hours_paid"
            ],
            "variable_pay": Decimal(str(
                variable_pay_by_employee.get(employee_id, ZERO)
            )),
            "other_deductions": Decimal(str(
                other_deductions_by_employee.get(employee_id, ZERO)
            )),
            "overtime_eligible": (
                employee_id in overtime_eligible_employee_ids
            ),
        })

    return payroll_inputs


def get_overtime_eligible_employee_ids(
    db: Session,
    period_start: date,
    period_end: date,
) -> set[str]:
    """
    Find employees whose most recent applicable role
    allows overtime compensation.
    """

    statement = text("""
        SELECT employee_id
        FROM (
            SELECT
                ea.employee_id,
                r.overtime_eligible,
                ROW_NUMBER() OVER (
                    PARTITION BY ea.employee_id
                    ORDER BY ea.effective_from DESC
                ) AS row_number
            FROM employee_assignments ea
            JOIN roles r ON r.role_id = ea.role_id
            WHERE ea.effective_from <= :period_end
              AND (
                  ea.effective_to IS NULL
                  OR ea.effective_to >= :period_start
              )
        ) assignments
        WHERE row_number = 1
          AND UPPER(TRIM(overtime_eligible)) = 'Y'
    """)

    result = db.execute(
        statement,
        {
            "period_start": period_start,
            "period_end": period_end,
        },
    )

    return {row.employee_id for row in result}


def load_payroll_tax_configuration(
    db: Session,
    financial_year: str,
) -> tuple[list[dict], dict]:
    """
    Load NEW-regime tax slabs and tax parameters
    directly from PostgreSQL.
    """

    # Load active NEW-regime tax slabs for the financial year.
    slab_statement = (
        select(TaxSlab)
        .where(
            TaxSlab.financial_year == financial_year,
            TaxSlab.tax_regime == "NEW",
            TaxSlab.is_active.is_(True),
        )
        .order_by(TaxSlab.lower_limit)
    )

    slab_records = db.scalars(slab_statement).all()

    if not slab_records:
        raise ValueError(
            f"No NEW-regime tax slabs found for {financial_year}"
        )

    # Map database column names to the existing calculator format.
    tax_slabs = [
        {
            "financial_year": slab.financial_year,
            "income_from": slab.lower_limit,
            "income_to": slab.upper_limit,
            "rate_percent": slab.tax_rate,
        }
        for slab in slab_records
    ]

    # Load active tax parameters for the same financial year.
    parameter_statement = select(TaxParameter).where(
        TaxParameter.financial_year == financial_year,
        TaxParameter.tax_regime == "NEW",
        TaxParameter.is_active.is_(True),
    )

    parameter_records = db.scalars(parameter_statement).all()

    tax_parameters = {
        record.parameter_name: record.parameter_value
        for record in parameter_records
    }

    # Validate all parameters required by the existing calculator.
    required_parameters = {
        "standard_deduction",
        "rebate_threshold_taxable",
        "health_education_cess_percent",
    }

    missing = required_parameters - tax_parameters.keys()

    if missing:
        raise ValueError(
            f"Missing tax parameters for {financial_year}: "
            f"{sorted(missing)}"
        )

    return tax_slabs, tax_parameters


def calculate_monthly_payroll_preview(
    db: Session,
    run_id: str,
    period_start: date,
    period_end: date,
    variable_pay_by_employee: dict[str, Decimal] | None = None,
    other_deductions_by_employee: dict[str, Decimal] | None = None,
) -> list[dict]:
    """
    Build employee inputs and calculate monthly payslip values
    in-memory without persisting records.
    """

    # Identify employees entitled to overtime pay.
    eligible_ids = get_overtime_eligible_employee_ids(
        db,
        period_start,
        period_end,
    )

    # Generate attendance-adjusted salary inputs.
    inputs = build_monthly_payroll_inputs(
        db=db,
        run_id=run_id,
        period_start=period_start,
        period_end=period_end,
        overtime_eligible_employee_ids=eligible_ids,
        variable_pay_by_employee=variable_pay_by_employee,
        other_deductions_by_employee=other_deductions_by_employee,
    )

    if not inputs:
        raise ValueError(
            "No employee salary inputs found for this period."
        )

    # Determine the Indian financial year (April to March).
    if period_start.month >= 4:
        financial_year = (
            f"FY{period_start.year}-"
            f"{str(period_start.year + 1)[-2:]}"
        )
    else:
        financial_year = (
            f"FY{period_start.year - 1}-"
            f"{str(period_start.year)[-2:]}"
        )

    # Load tax configuration from PostgreSQL.
    tax_slabs, tax_parameters = load_payroll_tax_configuration(
        db=db,
        financial_year=financial_year,
    )

    payroll_parameters = load_payroll_parameters_configuration(
    db=db,
    financial_year=financial_year,
)
    
    # Load PF and ESI configuration from PostgreSQL.
    statutory_config = load_statutory_configuration(
    db=db,
    financial_year=financial_year,
)

    results = []

    # Calculate payroll for every employee.
    for row in inputs:
        result = calculate_employee_month(
            row=row,
            tax_slabs=tax_slabs,
            tax_parameters=tax_parameters,
            statutory_config=statutory_config,
    payroll_parameters=payroll_parameters,
            overtime_eligible=row["overtime_eligible"],
        )

        results.append(result)

    return results


def load_statutory_configuration(db, financial_year: str):
    """Load active PF and ESI settings from PostgreSQL."""

    records = db.scalars(
        select(StatutoryRate).where(
            StatutoryRate.financial_year == financial_year,
            StatutoryRate.is_active.is_(True),
        )
    ).all()

    if not records:
        raise ValueError(
            f"No statutory configuration found for {financial_year}"
        )

    configuration = {}

    for record in records:
        configuration[record.component.upper()] = {
            "employee_rate": Decimal(str(record.employee_rate)),
            "employer_rate": Decimal(str(record.employer_rate)),
            "wage_ceiling": (
                Decimal(str(record.wage_ceiling))
                if record.wage_ceiling is not None else None
            ),
            "wage_limit": (
                Decimal(str(record.wage_limit))
                if record.wage_limit is not None else None
            ),
        }

    if "PF" not in configuration or "ESI" not in configuration:
        raise ValueError(
            f"Both PF and ESI configuration are required for {financial_year}"
        )

    return configuration

def load_payroll_parameters_configuration(db, financial_year: str):
    records = db.scalars(
        select(PayrollParameter).where(
            PayrollParameter.financial_year == financial_year,
            PayrollParameter.is_active.is_(True),
        )
    ).all()

    if not records:
        raise ValueError(
            f"No payroll parameters found for {financial_year}"
        )

    configuration = {
        record.parameter_name: Decimal(str(record.parameter_value))
        for record in records
    }

    required = {
        "PT_MONTHLY",
        "PT_GROSS_THRESHOLD",
        "OT_MULTIPLIER",
        "OT_MONTHLY_CAP_HOURS",
        "WORKING_HOURS_PER_MONTH",
    }

    missing = required - configuration.keys()

    if missing:
        raise ValueError(
            f"Missing payroll parameters: {sorted(missing)}"
        )

    return configuration
