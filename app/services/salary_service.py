'''THIS FILE IS USED FOR MANAGING SALARY STRUCTURES AND REVISIONS IN THE SYSTEM.
IT PROVIDES FUNCTIONS TO RETRIEVE SALARY STRUCTURES AND REVISION HISTORY FOR EMPLOYEES,
 ENSURING DATA INTEGRITY AND ACCURATE RECORD-KEEPING.'''

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Employee, SalaryStructure, SalaryRevision


def get_structure(
    db: Session,
    employee_id: str,
    effective_date: date,
) -> list[SalaryStructure]:
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise ValueError(f"Employee {employee_id} not found")

    statement = (
        select(SalaryStructure)
        .where(
            SalaryStructure.employee_id == employee_id,
            SalaryStructure.effective_from <= effective_date,
            (
                (SalaryStructure.effective_to.is_(None))
                | (SalaryStructure.effective_to >= effective_date)
            ),
        )
        .order_by(SalaryStructure.component_id)
    )

    return list(db.scalars(statement).all())


def get_revision_history(
    db: Session,
    employee_id: str,
    skip: int = 0,
    limit: int = 20,
) -> list[SalaryRevision]:
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise ValueError(f"Employee {employee_id} not found")

    statement = (
        select(SalaryRevision)
        .where(SalaryRevision.employee_id == employee_id)
        .order_by(
            SalaryRevision.effective_from.desc(),
            SalaryRevision.revision_id.desc(),
        )
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(statement).all())
