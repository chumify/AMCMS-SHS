"""FastAPI application entry point for AMCMS."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine
from app.models.attendance import AttendanceRecord, AttendanceSession, StudentQrToken
from app.models.user import Base
from app.models import workflow as workflow_models
from app.database_migrations import upgrade_attendance_columns
from app.routers import all_routers

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown events."""
    logger.info("AMCMS API starting up (env=%s)", settings.APP_ENV)
    Base.metadata.create_all(bind=engine)
    upgrade_attendance_columns()
    if settings.APP_ENV == "development" and settings.DATABASE_URL.startswith("sqlite"):
        from app.seed_demo_accounts import seed_demo_accounts

        created_count = seed_demo_accounts()
        logger.info("Local demo database ready; %s demo account(s) created", created_count)
    yield
    logger.info("AMCMS API shutting down")


app = FastAPI(
    title="AMCMS API",
    description="Attendance Monitoring and Case Management System API",
    version="1.0.0",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS middleware
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Register routers
# ---------------------------------------------------------------------------
for router in all_routers:
    app.include_router(router, prefix="/api")


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/api/health", tags=["Health"])
async def health_check():
    """Return a simple health status for monitoring and readiness probes."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "env": settings.APP_ENV,
    }
