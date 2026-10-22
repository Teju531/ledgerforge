from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from datetime import datetime
from app.dependencies import get_db
from app.models import Employee, EmployeeAssignment
from app.schemas.employee import (
    EmployeeUpdate,
    EmployeeCreate,
    EmployeeResponse,
)
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
router = APIRouter(
    prefix="/employees",
    tags=["Employees"],
)
from sqlalchemy import or_, select

@router.get("/", response_model=list[EmployeeResponse])
def list_employees(
    search: str | None = Query(default=None, min_length=1),
    department_id: str | None = Query(default=None, min_length=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    statement = select(Employee)

    if search:
        search_term = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                Employee.first_name.ilike(search_term),
                Employee.last_name.ilike(search_term),
                Employee.work_email.ilike(search_term),
            )
        )

    if department_id:
        statement = statement.where(
            Employee.department_id == department_id
        )

    statement = (
        statement
        .order_by(Employee.employee_id)
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all()




@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(
    employee_id: str,
    db: Session = Depends(get_db),
):
    print(f"STEP 1: Looking up employee {employee_id}", flush=True)

    employee = db.get(Employee, employee_id)

    print("STEP 2: Database lookup completed", flush=True)

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    print("STEP 3: Employee found; returning response", flush=True)

    return employee


@router.get("/{employee_id}/team", response_model=list[EmployeeResponse])
def get_employee_team(
    employee_id: str,
    db: Session = Depends(get_db),
):
    # Check whether the manager exists
    manager = db.get(Employee, employee_id)

    if manager is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    # Find employees who report directly to this manager
    statement = (
        select(Employee)
        .where(Employee.manager_id == employee_id)
        .order_by(Employee.employee_id)
    )

    return db.scalars(statement).all()


@router.post("/", response_model=EmployeeResponse, status_code=201)
def create_employee(
    employee_data: EmployeeCreate,
    db: Session = Depends(get_db),
):
    employee_values = employee_data.model_dump()

    employee_values["full_name"] = (
        f"{employee_values['first_name']} "
        f"{employee_values['last_name']}"
    )
    employee_values["created_at"] = datetime.now()
    employee = Employee(**employee_values)

    try:
        db.add(employee)
        db.commit()
        db.refresh(employee)
    except IntegrityError as e:
        db.rollback()
        print("DATABASE ERROR:", e.orig, flush=True)
        raise HTTPException(
            status_code=409,
            detail="Employee ID, email, or related record already exists or is invalid",
        )

    return employee


@router.patch("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: str,
    employee_data: EmployeeUpdate,
    db: Session = Depends(get_db),
):
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    update_data = employee_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(employee, field, value)

    try:
        db.commit()
        db.refresh(employee)
    except IntegrityError as e:
        db.rollback()
        print("DATABASE ERROR:", e.orig, flush=True)
        raise HTTPException(
            status_code=409,
            detail="Update violates a database constraint",
        )

    return employee


@router.delete("/{employee_id}", status_code=204)
def delete_employee(
    employee_id: str,
    db: Session = Depends(get_db),
):
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    assignment_exists = db.scalar(
        select(EmployeeAssignment.assignment_id)
        .where(EmployeeAssignment.employee_id == employee_id)
        .limit(1)
    )

    if assignment_exists:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete employee because assignment records exist",
        )

    db.delete(employee)
    db.commit()


