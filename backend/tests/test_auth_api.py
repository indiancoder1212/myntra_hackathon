from fastapi.testclient import TestClient

from app.main import app


def test_auth_routes_are_registered() -> None:
    paths = app.openapi()["paths"]
    assert "/api/v1/auth/register" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/auth/refresh" in paths
    assert "/api/v1/auth/logout" in paths
    assert "/api/v1/auth/me" in paths


def test_me_requires_bearer_token() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_registration_rejects_weak_password_before_database_access() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "student@example.com", "password": "short"},
    )
    assert response.status_code == 422
