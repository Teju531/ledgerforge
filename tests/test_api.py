
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_departments():
    response = client.get("/departments")

    assert response.status_code == 200

    departments = response.json()
    assert len(departments) == 11
    assert departments[0]["name"] == "Executive Office"


def test_list_employees():
    response = client.get("/employees/")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_employee_pagination():
    response = client.get("/employees/?skip=0&limit=5")

    assert response.status_code == 200
    assert len(response.json()) <= 5


def test_employee_search():
    response = client.get("/employees/?search=Ganesh")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_existing_employee():
    response = client.get("/employees/EMP-0001")

    assert response.status_code == 200
    assert response.json()["employee_id"] == "EMP-0001"


def test_missing_employee_returns_404():
    response = client.get("/employees/EMP-NOTFOUND")

    assert response.status_code == 404


def test_get_employee_team():
    response = client.get("/employees/EMP-0001/team")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_missing_manager_team_returns_404():
    response = client.get("/employees/EMP-NOTFOUND/team")

    assert response.status_code == 404


def test_invalid_pagination_returns_422():
    response = client.get("/employees/?limit=0")

    assert response.status_code == 422
