from datetime import timedelta

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.core.timeutils import utcnow
from app.database.session import get_db
from app.models.device import Device
from app.models.health_snapshot import HealthSnapshot
from app.models.incident import Incident
from app.models.user import User
from app.services.discovery.interfaces import detect_local_interfaces
from app.services.discovery.service import resolve_target_network, run_discovery
from app.services.health.scoring import calculate_health, get_open_incidents
from app.services.incidents.detector import run_incident_detection
from app.services.monitoring.scheduler import scheduler

router = APIRouter(prefix="/api/network", tags=["network"])


class DiscoveryRequest(BaseModel):
    network_cidr: str | None = None  # if omitted, auto-detected or falls back to NETWORK_RANGE


@router.get("/interfaces")
def list_interfaces(current_user: User = Depends(get_current_user)):
    """Local network interfaces this machine can see - helps the operator pick a scan target."""
    interfaces = detect_local_interfaces()
    return {
        "interfaces": [i.__dict__ for i in interfaces],
        "suggested_target": resolve_target_network(),
    }


@router.get("/monitoring/status")
def monitoring_status(current_user: User = Depends(get_current_user)):
    """Lets the UI show whether background monitoring is alive and when it last ran."""
    settings = get_settings()
    return {
        "interval_seconds": settings.MONITOR_INTERVAL_SECONDS,
        "last_run_at": scheduler.last_run_at,
        "last_run_summary": scheduler.last_run_summary,
        "last_error": scheduler.last_error,
    }


@router.post("/discover")
def discover_devices(
    payload: DiscoveryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Runs an authorized ping sweep + ARP lookup against the target network
    and reconciles results into the Device table. Only scan networks you
    are authorized to test (see README - Test Network Setup).
    """
    summary = run_discovery(db, network_cidr=payload.network_cidr)
    incident_summary = run_incident_detection(db)
    return {
        "network_scanned": summary.network_scanned,
        "hosts_checked": summary.hosts_checked,
        "devices_online": summary.devices_online,
        "new_devices": summary.new_devices,
        "updated_devices": summary.updated_devices,
        "devices_marked_offline": summary.devices_marked_offline,
        "incidents_created": incident_summary["created"],
        "incidents_resolved": incident_summary["resolved"],
    }


@router.get("/health")
def get_network_health(db: Session = Depends(get_db)):
    devices = db.query(Device).all()
    all_incidents = db.query(Incident).all()
    open_incidents = get_open_incidents(all_incidents)

    breakdown = calculate_health(devices, open_incidents)

    # --- Trend: compare current score to the closest snapshot ~24h ago. ---
    # Falls back gracefully to null if the app hasn't been running long
    # enough to have 24h of history yet - we never fabricate a number.
    trend_pct: float | None = None
    reference_time = utcnow() - timedelta(hours=24)
    reference_snapshot = (
        db.query(HealthSnapshot)
        .filter(HealthSnapshot.recorded_at <= reference_time)
        .order_by(HealthSnapshot.recorded_at.desc())
        .first()
    )
    if reference_snapshot and reference_snapshot.score > 0:
        trend_pct = round(
            ((breakdown.total_score - reference_snapshot.score) / reference_snapshot.score) * 100, 1
        )

    return {
        "score": breakdown.total_score,
        "label": breakdown.label,
        "breakdown": {
            "availability": breakdown.availability_score,
            "latency": breakdown.latency_score,
            "packet_loss": breakdown.packet_loss_score,
            "incidents": breakdown.incident_score,
        },
        "weights": {
            "availability": 40,
            "latency": 20,
            "packet_loss": 20,
            "incidents": 20,
        },
        "explanation": breakdown.explanation,
        "trend_pct": trend_pct,
        "trend_reference": "24h ago" if reference_snapshot else None,
        "devices_total": len(devices),
        "devices_online": sum(1 for d in devices if d.status.value == "online"),
        "devices_offline": sum(1 for d in devices if d.status.value == "offline"),
        "active_incidents": len(open_incidents),
    }


@router.get("/health/history")
def get_health_history(
    hours: int = 24,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Recent health score snapshots, for a sparkline/trend chart on the dashboard."""
    since = utcnow() - timedelta(hours=hours)
    snapshots = (
        db.query(HealthSnapshot)
        .filter(HealthSnapshot.recorded_at >= since)
        .order_by(HealthSnapshot.recorded_at)
        .all()
    )
    return [
        {"recorded_at": s.recorded_at, "score": s.score, "label": s.label} for s in snapshots
    ]
