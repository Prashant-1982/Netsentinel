"""
NetSentinel backend entrypoint.

Run with:
    uvicorn app.main:app --reload --port 8000
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import ai_assistant, analytics, audit_logs, auth, demo, devices, incidents, network, reports, system, topology
from app.api import settings as settings_api
from app.core.config import get_settings
from app.core.security import hash_password
from app.database.session import SessionLocal, init_db
from app.models.user import User
from app.services.monitoring.scheduler import scheduler

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description="See Your Network. Understand the Problem. Take Action.",
    version="1.0.1",
)

# Dev-friendly CORS: the Vite dev server runs on a different port than the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(devices.router)
app.include_router(incidents.router)
app.include_router(network.router)
app.include_router(system.router)
app.include_router(analytics.router)
app.include_router(topology.router)
app.include_router(reports.router)
app.include_router(audit_logs.router)
app.include_router(ai_assistant.router)
app.include_router(demo.router)
app.include_router(settings_api.router)


def _bootstrap_admin_user() -> None:
    """Create a default admin account on first run if no users exist yet."""
    db = SessionLocal()
    try:
        if db.query(User).count() == 0:
            admin = User(
                username=settings.DEFAULT_ADMIN_USERNAME,
                password_hash=hash_password(settings.DEFAULT_ADMIN_PASSWORD),
            )
            db.add(admin)
            db.commit()
    finally:
        db.close()


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    _bootstrap_admin_user()
    scheduler.start()


@app.on_event("shutdown")
def on_shutdown() -> None:
    scheduler.stop()


@app.get("/api/health-check", tags=["system"])
def health_check():
    """Simple liveness probe - not to be confused with /api/network/health."""
    return {"status": "ok", "app": settings.APP_NAME}
