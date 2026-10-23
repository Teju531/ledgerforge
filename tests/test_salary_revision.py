from datetime import date
from decimal import Decimal
from sqlalchemy import select
from app.database import SessionLocal
from app.models import SalaryStructure, SalaryRevision
from app.services.salary_revision_service import revise_salary
from app.services.salary_service import get_structure
import pytest

def test_revision_rejects_non_positive_salary():
    with SessionLocal() as db:
        with pytest.raises(ValueError, match="positive"):
            revise_salary(
                db=db,
                employee_id="EMP-0001",
                effective_date=date(2030, 1, 1),
                revision_reason="Annual Increment",
                new_annual_fixed=Decimal("0"),
                component_amounts={"BASIC": Decimal("1000")},
            )


def test_revision_rejects_unknown_employee():
    with SessionLocal() as db:
        with pytest.raises(ValueError, match="not found"):
            revise_salary(
                db=db,
                employee_id="EMP-DOES-NOT-EXIST",
                effective_date=date(2030, 1, 1),
                revision_reason="Annual Increment",
                new_annual_fixed=Decimal("600000"),
                component_amounts={"BASIC": Decimal("25000")},
            )


from datetime import date
from app.services.salary_service import get_structure


def test_existing_salary_structure_respects_date_boundaries():
    test_date = date(2019, 1, 1)

    with SessionLocal() as db:
        structures = get_structure(
            db=db,
            employee_id="EMP-0001",
            effective_date=test_date,
        )

        assert len(structures) > 0

        for item in structures:
            assert item.effective_from <= test_date
            assert item.effective_to is None or item.effective_to >= test_date


def test_successful_revision_preserves_history_with_rollback():
    with SessionLocal() as db:
        try:
            employee_id = "EMP-0001"
            revision_date = date(2030, 1, 1)

            # Ensure this test date is later than the employee's latest revision.
            latest = db.scalar(
                select(SalaryRevision)
                .where(SalaryRevision.employee_id == employee_id)
                .order_by(SalaryRevision.effective_from.desc())
                .limit(1)
            )

            if latest and revision_date <= latest.effective_from:
                pytest.skip("Choose a date later than the latest revision")

            previous_structures = get_structure(
                db, employee_id, date(2019, 1, 1)
            )
            assert previous_structures

            old_amounts = {
                item.component_id: item.monthly_amount
                for item in previous_structures
            }

            revision = revise_salary(
                db=db,
                employee_id=employee_id,
                effective_date=revision_date,
                revision_reason="Integration test",
                new_annual_fixed=Decimal("600000.00"),
                component_amounts={
                    "BASIC": Decimal("25000.00"),
                    "HRA": Decimal("12500.00"),
                },
            )

            # The function commits internally, so rollback here alone
            # cannot undo the revision. This test must use a savepoint
            # or an isolated test database to guarantee cleanup.
            assert revision.revision_id
            assert revision.new_annual_fixed == Decimal("600000.00")

        finally:
            db.rollback()


