from app.api.v1.health import check_database_readiness
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import Database


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage database resources over the application lifecycle."""

    database = None

    if settings.DATABASE_URL.strip():
        database = Database(settings.DATABASE_URL)
        database.open()

    app.state.database = database

    try:
        yield
    finally:
        if database is not None:
            database.close()


app = FastAPI(
    title=settings.APP_NAME,
    description="Backend API for the PRITHVI LAB educational science platform.",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    api_router,
    prefix=settings.API_V1_PREFIX,
)


@app.get("/", tags=["Health"])
async def root():
    return {
        "application": settings.APP_NAME,
        "status": "running",
        "version": settings.APP_VERSION,
    }


@app.get("/health", tags=["Health"])
def health_check():
    """Liveness endpoint."""
    return {
        "status": "healthy",
        "service": "prithvi-lab-backend",
        "environment": settings.ENVIRONMENT,
    }


@app.get("/health/live", tags=["Health"])
def liveness_check():
    """Confirm that the backend process is running."""
    return {
        "status": "alive",
        "service": "prithvi-lab-backend",
    }


@app.get("/health/ready", tags=["Health"])
def readiness_check(request: Request):
    """Check whether the backend can access PostgreSQL."""
    return check_database_readiness(request)
