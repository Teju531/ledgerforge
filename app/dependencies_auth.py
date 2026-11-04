'''THIS FILE IS USED FOR AUTHENTICATING API REQUESTS USING JWT TOKENS.
IT PROVIDES DEPENDENCIES TO EXTRACT AND VERIFY THE TOKEN, RETRIEVE THE AUTHENTICATED EMPLOYEE,
 AND CHECK PERMISSIONS FOR PAYSLIP ACCESS.'''

import os
from pathlib import Path

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.models.employee import Employee
from app.models.user import User

PROJECT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_DIR / ".env")

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not SECRET_KEY:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication is not configured",
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "uid", "exp"]},
        )
        user_id = payload["uid"]

    except (jwt.InvalidTokenError, KeyError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.query(User).filter(User.user_id == user_id).first()

    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated",
        )

    return user


def get_current_employee(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Employee:
    employee = db.query(Employee).filter(
        Employee.employee_id == current_user.employee_id
    ).first()

    if employee is None:
        raise HTTPException(
            status_code=401,
            detail="Employee record not found",
        )

    return employee


def require_roles(*allowed_roles: str):
    def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource",
            )
        return current_user

    return role_checker


def can_access_payslip(
    target_employee_id: str,
    current_employee: Employee,
    db: Session,
) -> bool:
    if current_employee.employee_id == target_employee_id:
        return True

    user = db.query(User).filter(
        User.employee_id == current_employee.employee_id
    ).first()

    return user is not None and user.role in {"HR", "ADMIN"}
