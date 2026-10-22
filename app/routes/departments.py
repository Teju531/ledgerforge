from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.models import Department

router = APIRouter(tags=["Departments"])


@router.get("/departments")
def list_departments(db: Session = Depends(get_db)):
    statement = (
        select(Department)
        .order_by(Department.department_id)
    )

    departments = db.scalars(statement).all()

    return [
        {
            "department_id": department.department_id,
            "name": department.department_name,
        }
        for department in departments
    ]
