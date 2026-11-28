"""
SQLAlchemy engine/session setup.

Uses SQLite for initial development. The connection string lives in
DATABASE_URL so swapping to PostgreSQL later is a one-line change plus
adding the appropriate driver to requirements.txt.
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import get_settings

settings = get_settings()

# check_same_thread is only needed for SQLite; harmless to gate on the URL.
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator:
    """FastAPI dependency that yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables. Called once at application startup."""
    # Import models here so they're registered on Base.metadata before create_all.
    from app.models import (  # noqa: F401
        audit_log,
        device,
        health_snapshot,
        incident,
        metric,
        report,
        runtime_settings,
        user,
    )

    Base.metadata.create_all(bind=engine)
