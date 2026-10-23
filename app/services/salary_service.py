from datetime import date
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Employee, SalaryStructure, SalaryRevision
from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Employee,
    SalaryComponent,
    SalaryRevision,
    SalaryStructure,
)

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
) -> list[SalaryRevision]:
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise ValueError(f"Employee {employee_id} not found")

    statement = (
        select(SalaryRevision)
        .where(SalaryRevision.employee_id == employee_id)
        .order_by(SalaryRevision.effective_from.desc())
    )

    return list(db.scalars(statement).all())
