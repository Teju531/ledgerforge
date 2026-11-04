# Standard library imports for timestamp recording
from datetime import datetime

# FastAPI framework tools for routing, dependency injection, HTTP status exceptions, and query params
from fastapi import APIRouter, Depends, HTTPException, Query
# SQLAlchemy expressions, query constructors, and error types
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

# Local application database session and authentication dependencies
from app.dependencies import get_db
from app.dependencies_auth import get_current_user, require_roles
# Domain ORM models
from app.models import Employee, EmployeeAssignment
from app.models.user import User
# Pydantic schemas for request validation and response serialization
from app.schemas.employee import (
    EmployeeUpdate,
    EmployeeCreate,
    EmployeeResponse,
)

# Instantiate API router for employee management endpoints
router = APIRouter(
    prefix="/employees",
    tags=["Employees"],
)


# List employees: restricted to ADMIN and HR roles with pagination and search filters
@router.get("/", response_model=list[EmployeeResponse])
def list_employees(
    search: str | None = Query(default=None, min_length=1),
    department_id: str | None = Query(default=None, min_length=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_roles("ADMIN", "HR")),
    db: Session = Depends(get_db),
):
    """
    Search and paginate through active employee records.
    Filters by text search across names and work email, or by department.
    """
    statement = select(Employee)

    # Apply case-insensitive wildcard substring matching across name and email fields
    if search:
        search_term = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                Employee.first_name.ilike(search_term),
                Employee.last_name.ilike(search_term),
                Employee.work_email.ilike(search_term),
            )
        )

    # Filter by specific department identifier
    if department_id:
        statement = statement.where(
            Employee.department_id == department_id
        )

    # Apply stable ordering and window pagination
    statement = (
        statement
        .order_by(Employee.employee_id)
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all()


# View employee: ADMIN and HR can view anyone; regular EMPLOYEE users can only view their own record
@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(
    employee_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Fetch details for an individual employee by primary key.
    Enforces self-access check for non-administrative users.
    """
    employee = db.get(Employee, employee_id)

    # Return 404 if record does not exist
    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    # RBAC data isolation: standard employees cannot inspect other personnel files
    if (
        current_user.role == "EMPLOYEE"
        and current_user.employee_id != employee_id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only view your own employee record",
        )

    return employee


# View team: ADMIN and HR only
@router.get("/{employee_id}/team", response_model=list[EmployeeResponse])
def get_employee_team(
    employee_id: str,
    current_user: User = Depends(require_roles("ADMIN", "HR")),
    db: Session = Depends(get_db),
):
    """
    Retrieve all direct reports assigned to the specified manager ID.
    """
    manager = db.get(Employee, employee_id)

    # Validate manager existence
    if manager is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    # Query all direct reports where manager_id matches the target employee
    statement = (
        select(Employee)
        .where(Employee.manager_id == employee_id)
        .order_by(Employee.employee_id)
    )

    return db.scalars(statement).all()


# Create employee: restricted to ADMIN and HR roles
@router.post("/", response_model=EmployeeResponse, status_code=201)
def create_employee(
    employee_data: EmployeeCreate,
    current_user: User = Depends(require_roles("ADMIN", "HR")),
    db: Session = Depends(get_db),
):
    """
    Register and persist a new employee record.
    Calculates composite full name and stamps creation audit timestamp.
    """
    employee_values = employee_data.model_dump()

    # Pre-populate computed full name and system timestamp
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
        # Roll back failed transaction to maintain clean session state
        db.rollback()
        print("DATABASE ERROR:", e.orig, flush=True)
        raise HTTPException(
            status_code=409,
            detail="Employee ID, email, or related record already exists or is invalid",
        )

    return employee


# Update employee: restricted to ADMIN and HR roles
@router.patch("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: str,
    employee_data: EmployeeUpdate,
    current_user: User = Depends(require_roles("ADMIN", "HR")),
    db: Session = Depends(get_db),
):
    """
    Perform a partial update on existing employee attributes.
    """
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    # Extract only explicitly supplied fields
    update_data = employee_data.model_dump(exclude_unset=True)

    # Dynamically assign modified attributes
    for field, value in update_data.items():
        setattr(employee, field, value)

    try:
        db.commit()
        db.refresh(employee)
    except IntegrityError as e:
        # Catch foreign key, unique, or check constraint violations
        db.rollback()
        print("DATABASE ERROR:", e.orig, flush=True)
        raise HTTPException(
            status_code=409,
            detail="Update violates a database constraint",
        )

    return employee


# Delete employee: restricted to ADMIN role only
@router.delete("/{employee_id}", status_code=204)
def delete_employee(
    employee_id: str,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    """
    Remove an employee record from the system.
    Guards against orphaned dependencies by verifying no assignment records exist.
    """
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    # Referential integrity guard: ensure no active or historical job assignments reference this employee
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