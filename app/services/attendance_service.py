'''THIS FILE IS USED FOR MANAGING ATTENDANCE RECORDS AND GENERATING MONTHLY SUMMARIES.
IT PROVIDES FUNCTIONS TO COUNT PRESENT, ABSENT, LATE, AND OVERTIME HOURS
 FOR EMPLOYEES BASED ON ATTENDANCE DATA STORED IN THE DATABASE.'''
from datetime import date
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session
from app.models.attendance import Attendance


def monthly_summary(
    db: Session,
    employee: str,
    month: str,
) -> dict:
    """
    Return an employee's attendance summary for a month.

    Args:
        db: SQLAlchemy database session.
        employee: Employee ID, for example EMP-0002.
        month: Month in YYYY-MM format, for example 2025-04.

    Missing checkout rule:
        Keep the attendance row and count its recorded status.
        Exclude its overtime until the checkout is verified.
    """
    try:
        year, month_number = map(int, month.split("-"))
        start_date = date(year, month_number, 1)
    except (ValueError, TypeError):
        raise ValueError("month must be in YYYY-MM format, e.g. 2025-04")

    if not 1 <= month_number <= 12:
        raise ValueError("month must be in YYYY-MM format, e.g. 2025-04")

    if month_number == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month_number + 1, 1)

    present_count = func.coalesce(
        func.sum(
            case((Attendance.status == "PRESENT", 1), else_=0)
        ),
        0,
    )

    wfh_count = func.coalesce(
        func.sum(
            case((Attendance.status == "WFH", 1), else_=0)
        ),
        0,
    )

    absent_count = func.coalesce(
        func.sum(
            case(
                (Attendance.status == "ABSENT_LOP", 1.0),
                (Attendance.status == "HALF_DAY_UNPAID", 0.5),
                else_=0.0,
            )
        ),
        0.0,
    )

    late_count = func.coalesce(
        func.sum(
            case((Attendance.late_flag == "Y", 1), else_=0)
        ),
        0,
    )

    overtime_total = func.coalesce(
        func.sum(
            case(
                (
                    Attendance.data_quality_flag == "MISSING_CHECKOUT",
                    0.0,
                ),
                else_=func.coalesce(Attendance.overtime_hours, 0.0),
            )
        ),
        0.0,
    )

    statement = (
        select(
            present_count.label("days_present"),
            wfh_count.label("work_from_home"),
            absent_count.label("absent_days"),
            late_count.label("late_days"),
            overtime_total.label("overtime_hours"),
        )
        .where(
            Attendance.employee_id == employee,
            Attendance.attendance_date >= start_date,
            Attendance.attendance_date < end_date,
        )
    )

    result = db.execute(statement).one()

    return {
        "employee_id": employee,
        "month": month,
        "days_present": int(result.days_present),
        "work_from_home": int(result.work_from_home),
        "absent_days": float(result.absent_days),
        "late_days": int(result.late_days),
        "overtime_hours": round(float(result.overtime_hours), 2),
    }
