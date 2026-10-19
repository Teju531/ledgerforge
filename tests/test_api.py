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
    assert departments[0]["name"] == "Engineering"
