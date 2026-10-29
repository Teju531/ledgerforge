import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from app.main import app

# Load environment variables (to read the secret key)
load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"

# Create a test client that sends mock HTTP requests to the FastAPI application
client = TestClient(app)


def create_test_token(employee_id: str) -> str:
    """Helper function to create a signed JWT token valid for 15 minutes."""
    payload = {
        "sub": employee_id,  # Subject: stores the ID of the employee logging in
        "exp": datetime.now(timezone.utc) + timedelta(minutes=15),  # Expiration time
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def test_employee_can_access_own_payslip():
    """Verify that an employee can view their own payslip.

    EMP-0002 generates a token and requests EMP-0002's payslip.
    Expected: HTTP 200 OK with the employee's payslip payload.
    """
    employee_id = "EMP-0002"
    run_id = "PR-2025-04"
    token = create_test_token(employee_id)

    # Send GET request with the bearer authentication token
    response = client.get(
        f"/payslips/{employee_id}/{run_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Must return 200 OK and match the requesting employee ID
    assert response.status_code == 200
    assert response.json()["employee_id"] == employee_id


def test_non_hr_employee_cannot_access_another_employees_payslip():
    """Verify that a regular (non-HR) employee cannot view someone else's payslip.

    EMP-0002 logs in and tries to fetch EMP-0001's payslip.
    Expected: HTTP 403 Forbidden with an unauthorized error message.
    """
    stranger_id = "EMP-0002"
    target_employee_id = "EMP-0001"
    run_id = "PR-2025-04"
    token = create_test_token(stranger_id)

    # Attempt to access a different employee's payslip
    response = client.get(
        f"/payslips/{target_employee_id}/{run_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Must be blocked with 403 Forbidden
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You are not authorized to access this payslip"
    )


def test_hr_employee_can_access_another_employees_payslip():
    """Verify that an HR employee can access another employee's payslip.

    An HR employee logs in and requests EMP-0002's payslip.
    Expected: HTTP 200 OK because HR privileges permit viewing all staff payslips.
    """
    # Replace this ID with an employee record that holds an HR role in your database
    hr_employee_id =  "EMP-0011"
    target_employee_id = "EMP-0002"
    run_id = "PR-2025-04"
    token = create_test_token(hr_employee_id)

    # Request target employee's payslip using HR credentials
    response = client.get(
        f"/payslips/{target_employee_id}/{run_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # HR role should successfully get the record (200 OK)
    assert response.status_code == 200
    assert response.json()["employee_id"] == target_employee_id


def test_employee_can_download_own_payslip_pdf():
    employee_id = "EMP-0002"
    run_id = "PR-2025-04"
    token = create_test_token(employee_id)

    response = client.get(
        f"/payslips/{employee_id}/{run_id}/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_non_hr_employee_cannot_download_another_employees_pdf():
    stranger_id = "EMP-0002"
    target_employee_id = "EMP-0001"
    run_id = "PR-2025-04"
    token = create_test_token(stranger_id)

    response = client.get(
        f"/payslips/{target_employee_id}/{run_id}/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You are not authorized to access this payslip"
    )


def test_hr_employee_can_download_another_employees_pdf():
    hr_employee_id = "EMP-0011"
    target_employee_id = "EMP-0002"
    run_id = "PR-2025-04"
    token = create_test_token(hr_employee_id)

    response = client.get(
        f"/payslips/{target_employee_id}/{run_id}/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")
