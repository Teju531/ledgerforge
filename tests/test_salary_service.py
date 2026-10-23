from datetime import date
from app.database import SessionLocal
from app.services.salary_service import get_structure
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Employee, SalaryStructure, SalaryRevision

def test_get_structure_for_existing_employee():
    test_date = date(2019, 1, 1)

    with SessionLocal() as db:
        structures = get_structure(
            db=db,
            employee_id="EMP-0001",
            effective_date=test_date,
        )

        assert isinstance(structures, list)
        assert len(structures) > 0

        for structure in structures:
            assert structure.employee_id == "EMP-0001"
            assert structure.effective_from <= test_date

            if structure.effective_to is not None:
                assert structure.effective_to >= test_date


