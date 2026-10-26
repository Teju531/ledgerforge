import pytest

from app.database import SessionLocal
from app.services.attendance_service import monthly_summary


@pytest.mark.parametrize(
    ("employee_id", "expected"),
    [
        (
            "EMP-0002",
            {
                "days_present": 2,
                "work_from_home": 18,
                "absent_days": 0.0,
                "late_days": 1,
                "overtime_hours": 0.0,
            },
        ),
        (
            "EMP-0004",
            {
                "days_present": 12,
                "work_from_home": 5,
                "absent_days": 0.0,
                "late_days": 0,
                "overtime_hours": 0.0,
            },
        ),
        (
            "EMP-0006",
            {
                "days_present": 18,
                "work_from_home": 1,
                "absent_days": 0.0,
                "late_days": 1,
                "overtime_hours": 0.0,
            },
        ),
    ],
)
def test_monthly_summary_matches_csv(employee_id, expected):
    """Verify database summaries against manually checked CSV totals."""
    with SessionLocal() as db:
        result = monthly_summary(db, employee_id, "2025-04")

    for field, expected_value in expected.items():
        assert result[field] == pytest.approx(expected_value), (
            f"{employee_id}: incorrect {field}; "
            f"expected {expected_value}, got {result[field]}"
        )


def test_monthly_summary_rejects_invalid_month():
    with SessionLocal() as db:
        with pytest.raises(ValueError, match="YYYY-MM"):
            monthly_summary(db, "EMP-0002", "April 2025")


def test_monthly_summary_rejects_invalid_month_number():
    with SessionLocal() as db:
        with pytest.raises(ValueError, match="YYYY-MM"):
            monthly_summary(db, "EMP-0002", "2025-13")
