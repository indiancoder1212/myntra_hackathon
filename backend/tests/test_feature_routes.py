"""Contract checks for the Phase 3 feature route registration.

Use OpenAPI instead of app.routes: recent FastAPI versions may retain included
routers as internal router objects rather than flattening them immediately.
"""
from app.main import app


def test_phase_3_feature_routes_are_registered():
    paths = set(app.openapi()["paths"])
    expected = {
        "/api/v1/profile", "/api/v1/addresses", "/api/v1/cart",
        "/api/v1/cart/items", "/api/v1/wishlist",
        "/api/v1/orders/checkout", "/api/v1/orders",
        "/api/v1/outfits", "/api/v1/community/posts",
        "/api/v1/creators/apply", "/api/v1/creators/dashboard",
        "/api/v1/fit/profiles", "/api/v1/subscriptions/plans",
        "/api/v1/subscriptions", "/api/v1/notifications",
    }
    assert expected <= paths


def test_feature_routes_require_authentication():
    schema = app.openapi()
    protected_paths = (
        "/api/v1/profile", "/api/v1/addresses", "/api/v1/cart",
        "/api/v1/orders", "/api/v1/outfits", "/api/v1/community/posts",
        "/api/v1/creators/dashboard", "/api/v1/fit/profiles",
        "/api/v1/subscriptions", "/api/v1/notifications",
    )
    for path in protected_paths:
        operations = [
            operation
            for method, operation in schema["paths"][path].items()
            if method in {"get", "post", "put", "patch", "delete"}
        ]
        assert operations, f"No HTTP operations registered for {path}"
        assert all(operation.get("security") for operation in operations), (
            f"Expected bearer authentication on {path}"
        )
