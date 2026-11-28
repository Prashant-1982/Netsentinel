from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.services.settings.runtime import get_effective_settings, update_runtime_settings

router = APIRouter(prefix="/api/settings", tags=["settings"])


class SettingsUpdateRequest(BaseModel):
    monitor_interval_seconds: int | None = None
    latency_warning_ms: float | None = None
    latency_critical_ms: float | None = None
    packet_loss_warning_pct: float | None = None
    packet_loss_critical_pct: float | None = None


def _read_only_info() -> dict:
    settings = get_settings()
    return {
        "network_range": settings.NETWORK_RANGE,
        "ai_configured": settings.ai_configured,
        "ai_provider": settings.AI_PROVIDER,
        "ai_model": settings.active_ai_model,
        "demo_mode": settings.DEMO_MODE,
        "network_controller": "mock",
        "network_controller_is_real": False,
        "environment": settings.ENVIRONMENT,
    }


@router.get("")
def get_settings_view(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    effective = get_effective_settings(db)
    return {
        "editable": {
            "monitor_interval_seconds": effective.monitor_interval_seconds,
            "latency_warning_ms": effective.latency_warning_ms,
            "latency_critical_ms": effective.latency_critical_ms,
            "packet_loss_warning_pct": effective.packet_loss_warning_pct,
            "packet_loss_critical_pct": effective.packet_loss_critical_pct,
        },
        "read_only": _read_only_info(),
    }


@router.put("")
def update_settings_view(
    payload: SettingsUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        effective = update_runtime_settings(
            db,
            monitor_interval_seconds=payload.monitor_interval_seconds,
            latency_warning_ms=payload.latency_warning_ms,
            latency_critical_ms=payload.latency_critical_ms,
            packet_loss_warning_pct=payload.packet_loss_warning_pct,
            packet_loss_critical_pct=payload.packet_loss_critical_pct,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {
        "editable": {
            "monitor_interval_seconds": effective.monitor_interval_seconds,
            "latency_warning_ms": effective.latency_warning_ms,
            "latency_critical_ms": effective.latency_critical_ms,
            "packet_loss_warning_pct": effective.packet_loss_warning_pct,
            "packet_loss_critical_pct": effective.packet_loss_critical_pct,
        },
        "read_only": _read_only_info(),
    }
