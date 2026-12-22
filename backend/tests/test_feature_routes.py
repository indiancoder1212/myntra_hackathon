"""Contract checks for the registered feature APIs."""
from app.main import app


def test_phase_3_feature_routes_are_registered():
    paths = set(app.openapi()["paths"])
    expected = {
        "/api/v1/profile", "/api/v1/addresses", "/api/v1/cart",
        "/api/v1/cart/items", "/api/v1/wishlist",
        "/api/v1/orders/checkout", "/api/v1/orders",
        "/api/v1/outfits", "/api/v1/outfits/{outfit_id}",
        "/api/v1/community/posts", "/api/v1/community/saved",
        "/api/v1/community/liked", "/api/v1/community/following", "/api/v1/creators/apply",
        "/api/v1/creators/dashboard", "/api/v1/fit/profiles",
        "/api/v1/subscriptions/plans", "/api/v1/subscriptions",
        "/api/v1/notifications", "/api/v1/ai/stylist",
    }
    assert expected <= paths


def test_user_feature_routes_require_bearer_authentication():
    schema = app.openapi()
    protected_prefixes = (
        "/api/v1/profile", "/api/v1/addresses", "/api/v1/cart",
        "/api/v1/wishlist", "/api/v1/orders", "/api/v1/outfits",
        "/api/v1/community", "/api/v1/creators", "/api/v1/fit",
        "/api/v1/subscriptions", "/api/v1/notifications",
    )
    for path, path_item in schema["paths"].items():
        if not path.startswith(protected_prefixes) or path == "/api/v1/subscriptions/plans":
            continue
        for method, operation in path_item.items():
            if method in {"get", "post", "put", "patch", "delete"}:
                assert operation.get("security"), f"Expected bearer authentication on {path}"


def test_public_stylist_route_is_registered_without_provider_configuration():
    schema = app.openapi()
    assert "post" in schema["paths"]["/api/v1/ai/stylist"]
    assert not schema["paths"]["/api/v1/ai/stylist"]["post"].get("security")
