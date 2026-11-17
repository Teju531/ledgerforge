# Standard library imports for timestamp manipulation and UTC time zone handling
from datetime import datetime, timedelta, timezone

# JWT encoding utility and FastAPI test client
import jwt
from fastapi.testclient import TestClient

# Local database session provider, cryptographic auth constants, application instance, and User model
from app.database import SessionLocal
from app.dependencies_auth import SECRET_KEY, ALGORITHM
from app.main import app
from app.models.user import User

# Initialize test client against the primary FastAPI ASGI application
client = TestClient(app)


def create_test_token(employee_id=None, role="EMPLOYEE"):
    """
    Generate a signed JWT Bearer access token for test scenarios.

    Queries an active user by role (and optional employee_id), constructs standard JWT claims
    (sub, uid, iat, exp with 15-minute validity), and returns the HS256-encoded token string.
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

        # Standard JWT payload with a 15-minute expiration window
        payload = {
            "sub": user.employee_id,
            "uid": user.user_id,
            "iat": now,
            "exp": now + timedelta(minutes=15),
        }

        return jwt.encode(
            payload,
            SECRET_KEY,
            algorithm=ALGORITHM,
        )


def test_employee_can_access_own_payslip():
    """Verify that an employee can inspect their own structured payslip record."""
    employee_id = "EMP-0002"
    run_id = "PR-2025-04"

    token = create_test_token(employee_id=employee_id)

    # Request the employee's own payslip using their bearer token
    response = client.get(
        f"/api/v1/payslips/{employee_id}/{run_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert successful retrieval and accurate employee payload mapping
    assert response.status_code == 200
    assert response.json()["employee_id"] == employee_id


def test_non_hr_employee_cannot_access_another_employees_payslip():
    """Verify that a non-HR employee receives 403 Forbidden when accessing another employee's payslip."""
    stranger_id = "EMP-0002"
    target_employee_id = "EMP-0001"
    run_id = "PR-2025-04"

    token = create_test_token(
        employee_id=stranger_id,
        role="EMPLOYEE",
    )

    # Attempt cross-employee payslip access
    response = client.get(
        f"/api/v1/payslips/{target_employee_id}/{run_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert RBAC enforcement blocks unauthorized cross-user access
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You are not authorized to access this payslip"
    )


def test_hr_employee_can_access_another_employees_payslip():
    """Verify that an HR-privileged user can view payslips of other employees."""
    hr_employee_id = "EMP-0011"
    target_employee_id = "EMP-0002"
    run_id = "PR-2025-04"

    token = create_test_token(
        employee_id=hr_employee_id,
        role="HR",
    )

    # Issue GET request with HR privileges for a distinct employee
    response = client.get(
        f"/api/v1/payslips/{target_employee_id}/{run_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert that HR credentials successfully bypass single-user restrictions
    assert response.status_code == 200
    assert response.json()["employee_id"] == target_employee_id


def test_employee_can_download_own_payslip_pdf():
    """Verify that an employee can download their own payslip rendered as a PDF document."""
    employee_id = "EMP-0002"
    run_id = "PR-2025-04"

    token = create_test_token(employee_id=employee_id)

    # Request PDF export for the caller's own payslip
    response = client.get(
        f"/api/v1/payslips/{employee_id}/{run_id}/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert 200 OK, application/pdf media type, and valid magic byte header
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_non_hr_employee_cannot_download_another_employees_pdf():
    """Verify that a non-HR employee cannot download another employee's payslip PDF."""
    stranger_id = "EMP-0002"
    target_employee_id = "EMP-0001"
    run_id = "PR-2025-04"

    token = create_test_token(
        employee_id=stranger_id,
        role="EMPLOYEE",
    )

    # Attempt cross-employee PDF binary download
    response = client.get(
        f"/api/v1/payslips/{target_employee_id}/{run_id}/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert 403 Forbidden rejection
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You are not authorized to access this payslip"
    )


def test_hr_employee_can_download_another_employees_pdf():
    """Verify that an HR user can download the payslip PDF for any employee."""
    hr_employee_id = "EMP-0011"
    target_employee_id = "EMP-0002"
    run_id = "PR-2025-04"

    token = create_test_token(
        employee_id=hr_employee_id,
        role="HR",
    )

    # Issue GET request for another employee's PDF as an HR user
    response = client.get(
        f"/api/v1/payslips/{target_employee_id}/{run_id}/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert 200 OK, valid content-type, and PDF binary signature
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")