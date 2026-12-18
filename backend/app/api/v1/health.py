"""Health and readiness endpoints for PRITHVI LAB."""

from fastapi import APIRouter, HTTPException, Request, status

from app.core.config import get_settings

router = APIRouter(tags=["Health"])


def check_database_readiness(request: Request) -> dict:
    """Verify that the application database is configured and reachable."""

    database = getattr(request.app.state, "database", None)

    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured or available.",
        )

    try:
        healthy = database.check_health()
    except Exception:
        healthy = False

    if not healthy:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not healthy.",
        )

    return {
        "status": "ready",
        "database": "connected",
    }


@router.get("/")
def api_health_check():
    """Liveness endpoint."""

    settings = get_settings()

    return {
        "status": "healthy",
        "api_version": "v1",
        "application": settings.APP_NAME,
    }


@router.get("/live")
def api_liveness_check():
    """Confirm that the API process is running."""

    return {
        "status": "alive",
        "service": "prithvi-lab-backend",
    }


@router.get("/ready")
def api_readiness_check(request: Request):
    """Confirm that the API can serve database-backed requests."""

    return check_database_readiness(request)
