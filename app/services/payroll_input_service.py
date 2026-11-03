# Standard library collections and typing imports for grouped dictionary aggregation
from collections import defaultdict
from datetime import date
from decimal import Decimal

# SQLAlchemy query builder and database session type
from sqlalchemy import select
from sqlalchemy.orm import Session

# Local attendance database model
from app.models.attendance import Attendance

# Standard zero monetary/decimal constant quantized to 2 decimal places
ZERO = Decimal("0.00")


def get_monthly_attendance_summary(
    db: Session,
    period_start: date,
    period_end: date,
) -> dict[str, dict[str, Decimal]]:
    """
    Return monthly Loss of Pay (LOP) days and overtime hours for each employee within a date range.
    """

    # Query attendance status and overtime hours for all records within the payroll period window
    statement = select(
        Attendance.employee_id,
        Attendance.status,
        Attendance.overtime_hours,
    ).where(
        Attendance.attendance_date >= period_start,
        Attendance.attendance_date <= period_end,
    )

    records = db.execute(statement).all()

    # Initialize grouped structure with default zeroed metrics per employee
    summaries = defaultdict(
        lambda: {
            "lop_days": ZERO,
            "overtime_hours_paid": ZERO,
        }
    )

    # Deduction factor map for converting daily attendance statuses into fractional LOP days
    lop_rules = {
        "ABSENT_LOP": Decimal("1.00"),
        "UNPAID_LEAVE": Decimal("1.00"),
        "HALF_DAY_UNPAID": Decimal("0.50"),
    }

    # Aggregate LOP deductions and eligible overtime hours for each attendance entry
    for employee_id, status, overtime_hours in records:
        summary = summaries[employee_id]

        # Accumulate LOP deduction based on attendance status (defaults to 0 for regular work days)
        summary["lop_days"] += lop_rules.get(
            status,
            ZERO,
        )

        # Accumulate positive, finite overtime hours
        if overtime_hours is not None:
            hours = Decimal(str(overtime_hours))

            if hours.is_finite() and hours > ZERO:
                summary["overtime_hours_paid"] += hours

    # Quantize calculated values to standard 2-decimal precision
    for summary in summaries.values():
        summary["lop_days"] = summary["lop_days"].quantize(
            Decimal("0.01")
        )
        summary["overtime_hours_paid"] = summary[
            "overtime_hours_paid"
        ].quantize(Decimal("0.01"))

    # Return as a standard dictionary keyed by employee_id
    return dict(summaries)

# Import the SalaryStructure ORM model to query component breakdown definitions
from app.models.salary_structure import SalaryStructure


def get_monthly_salary_summary(
    db: Session,
    period_start: date,
    period_end: date,
) -> dict[str, dict[str, Decimal]]:
    """
    Return effective fixed salary components (fixed gross, basic, variable) for each employee.
    """

    # Fetch all active earning components overlapping with the target payroll window
    statement = select(SalaryStructure).where(
        SalaryStructure.effective_from <= period_end,
        (
            (SalaryStructure.effective_to.is_(None))
            | (SalaryStructure.effective_to >= period_start)
        ),
        SalaryStructure.component_type == "EARNING",
    )

    records = db.scalars(statement).all()

    # Deduplicate to preserve the most recent effective version for each (employee_id, component_name)
    latest_records = {}

    for record in records:
        key = (record.employee_id, record.component_name)
        existing = latest_records.get(key)

        if (
            existing is None
            or record.effective_from > existing.effective_from
        ):
            latest_records[key] = record

    # Initialize default structure to accumulate earnings breakdown per employee
    summaries = defaultdict(
        lambda: {
            "monthly_fixed_gross": ZERO,
            "basic": ZERO,
            "variable_pay": ZERO,
        }
    )

    # Sum monthly earnings and isolate the statutory basic salary component
    for record in latest_records.values():
        amount = Decimal(str(record.monthly_amount)).quantize(
            Decimal("0.01"),
            rounding=__import__("decimal").ROUND_HALF_UP,
        )
        summary = summaries[record.employee_id]

        # Accumulate toward total monthly fixed gross earnings
        summary["monthly_fixed_gross"] += amount

        # Identify base salary for statutory PF/ESI threshold calculations
        if record.component_name.strip().lower() == "basic salary":
            summary["basic"] += amount

    # Format and round each component to uniform 2-decimal currency precision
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
    Combine salary structure and attendance summaries into structured input records for payroll calculation.
    """

    # Chronological sanity check: period end must not precede period start
    if period_end < period_start:
        raise ValueError("Payroll period end cannot be before start.")

    # Retrieve aggregated attendance data (LOP days and OT hours) for the date range
    attendance = get_monthly_attendance_summary(
        db, period_start, period_end
    )

    # Retrieve active salary earnings (fixed gross and basic components) for the period
    salaries = get_monthly_salary_summary(
        db, period_start, period_end
    )

    # Calculate total calendar days in the pay period (inclusive of both boundaries)
    calendar_days = Decimal(
        (period_end - period_start).days + 1
    )

    # Default to an empty set if no overtime-eligible employee filter is supplied
    overtime_eligible_employee_ids = (
        overtime_eligible_employee_ids or set()
    )
    variable_pay_by_employee = variable_pay_by_employee or {}
    other_deductions_by_employee = other_deductions_by_employee or {}

    payroll_inputs = []

    # Map salary and attendance metrics into uniform calculation input dictionaries
    for employee_id, salary in salaries.items():
        # Fall back to zero LOP and zero OT if attendance records are absent
        attendance_data = attendance.get(
            employee_id,
            {
                "lop_days": ZERO,
                "overtime_hours_paid": ZERO,
            },
        )

        lop_days = attendance_data["lop_days"]
        payable_days = calendar_days - lop_days

        # Ensure loss of pay does not exceed total available calendar days
        if payable_days < ZERO:
            raise ValueError(
                f"LOP exceeds payroll period for employee {employee_id}"
            )

        # Assemble the normalized row expected by the payroll calculator engine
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

# Standard library imports for flat-file CSV parsing and path operations
import csv
from pathlib import Path

# SQLAlchemy raw text query construct
from sqlalchemy import text

# Import the employee month payroll calculation engine
from app.services.payroll_calculator import calculate_employee_month


def get_overtime_eligible_employee_ids(
    db: Session,
    period_start: date,
    period_end: date,
) -> set[str]:
    """Find employees whose most recent applicable role allows overtime compensation."""

    # Window query partitioning by employee to get their latest assignment overlapping the period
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
    financial_year: str,
    data_directory: str = "data/csv",
) -> tuple[list[dict], dict]:
    """Load the NEW-regime tax slabs and required statutory tax calculation parameters from CSV configuration."""

    directory = Path(data_directory)

    # Read and filter NEW-regime tax slabs for the designated financial year
    with (directory / "tax_slabs.csv").open(
        newline="", encoding="utf-8-sig"
    ) as file:
        tax_slabs = [
            row
            for row in csv.DictReader(file)
            if row["financial_year"] == financial_year
            and row["regime"].strip().upper() == "NEW"
        ]

    if not tax_slabs:
        raise ValueError(
            f"No NEW-regime tax slabs found for {financial_year}"
        )

    # Load key-value statutory tax parameters
    with (directory / "tax_parameters.csv").open(
        newline="", encoding="utf-8-sig"
    ) as file:
        tax_parameters = {
            row["parameter"]: row["value"]
            for row in csv.DictReader(file)
        }

    # Ensure all required calculation parameters are present
    required_parameters = {
        "standard_deduction",
        "rebate_threshold_taxable",
        "health_education_cess_percent",
    }

    missing = required_parameters - tax_parameters.keys()

    if missing:
        raise ValueError(
            f"Missing tax parameters: {sorted(missing)}"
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
    Build employee inputs and calculate monthly payslip values in-memory without persisting records.
    """

    # Identify all employees entitled to overtime pay based on role assignments
    eligible_ids = get_overtime_eligible_employee_ids(
        db, period_start, period_end
    )

    # Generate attendance-adjusted salary inputs for all active employees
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
        raise ValueError("No employee salary inputs found for this period.")

    # Determine standard Indian financial year (April to March cycle)
    if period_start.month >= 4:
        financial_year = (
            f"FY{period_start.year}-{str(period_start.year + 1)[-2:]}"
        )
    else:
        financial_year = (
            f"FY{period_start.year - 1}-{str(period_start.year)[-2:]}"
        )

    # Load tax slabs and rules corresponding to the derived financial year
    tax_slabs, tax_parameters = load_payroll_tax_configuration(
        financial_year
    )

    results = []

    # Run the calculator engine across every employee record
    for row in inputs:
        result = calculate_employee_month(
            row=row,
            tax_slabs=tax_slabs,
            tax_parameters=tax_parameters,
            overtime_eligible=row["overtime_eligible"],
        )
        results.append(result)

    return results