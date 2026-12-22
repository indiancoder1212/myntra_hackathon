from fastapi.testclient import TestClient

from app.main import app


def test_root_returns_service_metadata() -> None:
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.json()["name"] == "AUDEGENCY API"
    assert response.json()["status"] == "running"
    assert response.json()["api_version"] == "v1"


def test_liveness_does_not_require_database() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_readiness_confirms_database_connection() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "connected"}
