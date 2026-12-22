import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db_session

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/live", summary="Check process liveness")
async def liveness() -> dict[str, str]:
    """Return success when the API process is running; no database call is made."""
    return {"status": "ok", "service": settings.app_name}


@router.get("/ready", summary="Check service and database readiness")
async def readiness(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, str]:
    """Return success only when the configured PostgreSQL database can answer a query."""
    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.exception("Database readiness check failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not ready",
        ) from exc

    return {"status": "ready", "database": "connected"}
