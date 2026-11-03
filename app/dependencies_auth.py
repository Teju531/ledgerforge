'''THIS FILE IS USED FOR AUTHENTICATING API REQUESTS USING JWT TOKENS.
IT PROVIDES DEPENDENCIES TO EXTRACT AND VERIFY THE TOKEN, RETRIEVE THE AUTHENTICATED EMPLOYEE,
 AND CHECK PERMISSIONS FOR PAYSLIP ACCESS.'''
import os

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.models.employee import Employee
from app.models.roles import Role

# Load environment variables from the .env file
load_dotenv()

# Secret key used to verify the digital signature of JWT tokens
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"

# FastAPI Bearer scheme to extract "Authorization: Bearer <token>" from request headers
# auto_error=False prevents automatic 403 errors so we can return custom 401 messages
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_employee(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Employee:
    """Dependency to authenticate an incoming API request using a JWT token.

    Extracts the token, decodes the employee ID, verifies it in the database,
    and returns the authenticated Employee record.
    """
    # 1. Reject if no Authorization header or token was provided
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 2. Server configuration safeguard: Ensure SECRET_KEY is set in environment
    if not SECRET_KEY:
        raise HTTPException(
            status_code=500,
            detail="Authentication is not configured",
        )

    # 3. Decode and validate the JWT token
    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]},  # 'sub' (subject/user) and 'exp' (expiry) are mandatory
        )
        employee_id = payload["sub"]

    except (jwt.InvalidTokenError, KeyError, TypeError):
        # Triggered if token has expired, signature is invalid, or structure is malformed
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 4. Fetch the employee record from the database
    employee = db.query(Employee).filter(
        Employee.employee_id == employee_id
    ).first()

    # Reject if the token holds an ID that no longer exists in the company database
    if employee is None:
        raise HTTPException(
            status_code=401,
            detail="Authenticated employee not found",
        )

    return employee


def can_access_payslip(
    target_employee_id: str,
    current_employee: Employee,
    db: Session,
) -> bool:
    """Check whether the authenticated user has permission to view a specific payslip.

    Rules:
    - Any employee can view their own payslip.
    - Users with an HR role can view any employee's payslip.
    - All other users are blocked.
    """
    # Rule 1: Employees are always allowed to view their own payslip
    if current_employee.employee_id == target_employee_id:
        return True

    # Rule 2: Check if the logged-in user belongs to the HR department
    role = db.query(Role).filter(
        Role.role_id == current_employee.role_id
    ).first()

    # If the user has no role assigned, deny permission
    if role is None:
        return False

    # Allow access if "hr" appears anywhere in their role title (e.g., "HR Manager", "HR Executive")
    return "hr" in role.role_title.lower()