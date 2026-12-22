"""Contract tests for the public catalog API."""
from fastapi.testclient import TestClient

from app.main import app


def test_catalog_routes_are_in_openapi() -> None:
    with TestClient(app) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/catalog/categories" in paths
    assert "/api/v1/catalog/products" in paths
    assert "/api/v1/catalog/products/{slug}" in paths


def test_product_browse_rejects_invalid_price_range_before_database_access() -> None:
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/catalog/products",
            params={"min_price": 1000, "max_price": 500},
        )

    assert response.status_code == 422
    assert response.json()["detail"] == "min_price must be less than or equal to max_price"


def test_product_browse_rejects_page_size_over_limit() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/catalog/products", params={"page_size": 101})

    assert response.status_code == 422
