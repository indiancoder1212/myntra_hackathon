from fastapi import APIRouter

from app.api.v1.endpoints import ai_stylist, auth, catalog, features, health

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(catalog.router, prefix="/catalog", tags=["catalog"])
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(ai_stylist.router, prefix="/ai", tags=["ai-stylist"])
api_router.include_router(features.router, tags=["account", "commerce", "style-studio", "community", "creator", "fit", "subscriptions", "notifications"])
