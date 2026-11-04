# FastAPI routing tools and dependency injection primitives
from fastapi import APIRouter, Depends
# SQLAlchemy query constructs and session type annotation
from sqlalchemy import select
from sqlalchemy.orm import Session

# Local database session provider and user authentication dependency
from app.dependencies import get_db
from app.dependencies_auth import get_current_user
# ORM models for department lookup and user identity
from app.models import Department
from app.models.user import User

# Instantiate API router tagged for department-related endpoints
router = APIRouter(tags=["Departments"])


@router.get("/departments")
def list_departments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Retrieve an ordered list of all active organizational departments.

    Requires an authenticated user session (accessible by any valid role).
    Returns basic department identifiers and display names.
    """
    # Build query to fetch all departments ordered deterministically by primary key
    statement = (
        select(Department)
        .order_by(Department.department_id)
    )

    # Execute query and retrieve all model instances
    departments = db.scalars(statement).all()

    # Serialize results to a lightweight JSON response structure
    return [
        {
            "department_id": department.department_id,
            "name": department.department_name,
        }
        for department in departments
    ]