"""Database connections for Supabase client and SQLAlchemy engine."""

from __future__ import annotations

from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from supabase import Client, create_client

from app.config import settings

# ---------------------------------------------------------------------------
# Supabase client
# ---------------------------------------------------------------------------

_supabase_client: Client | None = None
_supabase_admin_client: Client | None = None


def get_supabase() -> Client:
    """Return the Supabase client used for public Auth operations."""
    global _supabase_client
    if _supabase_client is None:
        _supabase_client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_KEY,
        )
    return _supabase_client


def get_supabase_admin() -> Client:
    """Return the server-only client for Auth administration and private Storage."""
    global _supabase_admin_client
    if _supabase_admin_client is None:
        _supabase_admin_client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_SERVICE_KEY,
        )
    return _supabase_admin_client


# ---------------------------------------------------------------------------
# SQLAlchemy engine & session (direct PostgreSQL access)
# ---------------------------------------------------------------------------

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {},
    **({} if settings.DATABASE_URL.startswith("sqlite") else {"pool_size": 5, "max_overflow": 10}),
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


async def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a SQLAlchemy database session.

    The session is automatically closed when the request finishes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
