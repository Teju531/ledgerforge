# Standard library imports for temporal operations and UTC timezone handling
from datetime import datetime, timedelta, timezone

# JWT encode library and FastAPI HTTP test client
import jwt
from fastapi.testclient import TestClient

# Database session, core auth settings, FastAPI application instance, and User model
from app.database import SessionLocal
from app.dependencies_auth import SECRET_KEY, ALGORITHM
from app.main import app
from app.models.user import User

# Initialize the test client against the primary FastAPI application
client = TestClient(app)


def create_test_token(employee_id=None, role="EMPLOYEE"):
    """
    Generate a valid JWT bearer access token for testing authentication and RBAC.

    Queries an active user from the database matching the given role and optional employee ID,
    constructs the required JWT claims (sub, uid, iat, exp), and returns the signed token.
    """
    with SessionLocal() as db:
        query = db.query(User).filter(
            User.role == role,
            User.is_active.is_(True),
        )

        if employee_id:
            query = query.filter(User.employee_id == employee_id)

        user = query.first()

        assert user is not None, (
            f"No active {role} user found for employee {employee_id}"
        )

        now = datetime.now(timezone.utc)

        # Standard token payload with a 15-minute expiration window
        payload = {
            "sub": user.employee_id,
            "uid": user.user_id,
            "iat": now,
            "exp": now + timedelta(minutes=15),
        }

        return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def test_employee_can_access_own_payslip():
    """Verify that a standard employee can successfully view their own payslip data."""
    employee_id = "EMP-0002"
    run_id = "PR-2025-04"
    token = create_test_token(employee_id=employee_id)

    # Issue GET request with the employee's bearer token
    response = client.get(
        f"/api/v1/payslips/{employee_id}/{run_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert successful retrieval and accurate employee payload mapping
    assert response.status_code == 200
    assert response.json()["employee_id"] == employee_id


def test_non_hr_employee_cannot_access_another_employees_payslip():
    """Verify that a standard employee is forbidden from accessing another employee's payslip."""
    # Generate token for EMP-0002, but attempt to access EMP-0001
    token = create_test_token(employee_id="EMP-0002")

    response = client.get(
        "/api/v1/payslips/EMP-0001/PR-2025-04",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert 403 Forbidden with standard authorization error message
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You are not authorized to access this payslip"
    )


def test_hr_employee_can_access_another_employees_payslip():
    """Verify that an HR user has permission to inspect any employee's payslip."""
    token = create_test_token(role="HR")

    # Issue GET request as HR for employee EMP-0002
    response = client.get(
        "/api/v1/payslips/EMP-0002/PR-2025-04",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert successful access granted under HR role
    assert response.status_code == 200
    assert response.json()["employee_id"] == "EMP-0002"


def test_employee_can_download_own_payslip_pdf():
    """Verify that an employee can download their own generated payslip PDF binary."""
    employee_id = "EMP-0002"
    token = create_test_token(employee_id=employee_id)

    response = client.get(
        f"/api/v1/payslips/{employee_id}/PR-2025-04/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert 200 OK, application/pdf content type, and binary PDF header signature
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_non_hr_employee_cannot_download_another_employees_pdf():
    """Verify that a standard employee cannot download another employee's payslip PDF."""
    token = create_test_token(employee_id="EMP-0002")

    response = client.get(
        "/api/v1/payslips/EMP-0001/PR-2025-04/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert 403 Forbidden with standard rejection message
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You are not authorized to access this payslip"
    )


def test_hr_employee_can_download_another_employees_pdf():
    """Verify that an HR user can generate and download any employee's payslip PDF."""
    token = create_test_token(role="HR")

    response = client.get(
        "/api/v1/payslips/EMP-0002/PR-2025-04/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert successful PDF generation and download for privileged HR role
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")