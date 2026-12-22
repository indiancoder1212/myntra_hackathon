"""Contract checks for the Phase 3 feature route registration."""
from app.main import app


def test_phase_3_feature_routes_are_registered():
    paths = {route.path for route in app.routes}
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
    routes = {route.path: route for route in app.routes if hasattr(route, "dependant")}
    for path in (
        "/api/v1/profile", "/api/v1/addresses", "/api/v1/cart",
        "/api/v1/orders", "/api/v1/outfits", "/api/v1/community/posts",
        "/api/v1/creators/dashboard", "/api/v1/fit/profiles",
        "/api/v1/subscriptions", "/api/v1/notifications",
    ):
        route = routes[path]
        dependency_names = {dep.call.__name__ for dep in route.dependant.dependencies}
        assert "get_current_user" in dependency_names
