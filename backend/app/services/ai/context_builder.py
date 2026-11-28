"""
Context builder for Sentinel AI.

CRITICAL DESIGN CHOICE: the "Evidence" shown to the user is always
computed here, directly from the database - never generated or invented
by the AI model. The AI is only asked to narrate/explain evidence we
already collected, not to report metrics itself. This prevents the
assistant from hallucinating numbers that were never actually observed,
and means the Evidence section is trustworthy even when the AI is
unavailable or misconfigured.
"""
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.timeutils import utcnow
from app.models.device import Device
from app.models.incident import Incident, IncidentStatus
from app.models.metric import NetworkMetric
from app.services.health.scoring import calculate_health, get_open_incidents


def _find_mentioned_device(db: Session, question: str) -> Device | None:
    """Best-effort: if the question names a known device, focus the context on it."""
    devices = db.query(Device).all()
    lowered = question.lower()
    for device in devices:
        if device.name and device.name.lower() in lowered:
            return device
        if device.ip_address and device.ip_address in question:
            return device
    return None


def build_context(db: Session, question: str) -> dict:
    devices = db.query(Device).all()
    all_incidents = db.query(Incident).all()
    open_incidents = get_open_incidents(all_incidents)
    health = calculate_health(devices, open_incidents)

    context: dict = {
        "generated_at": utcnow().isoformat(),
        "network_health": {
            "score": health.total_score,
            "label": health.label,
            "explanation": health.explanation,
        },
        "devices_total": len(devices),
        "devices_online": sum(1 for d in devices if d.status.value == "online"),
        "devices_offline": sum(1 for d in devices if d.status.value == "offline"),
        "open_incidents": [
            {
                "id": i.id,
                "title": i.title,
                "severity": i.severity.value,
                "status": i.status.value,
                "observed_evidence": i.observed_evidence,
                "possible_cause": i.possible_cause,
                "recommended_action": i.recommended_action,
                "affected_device_ids": i.affected_device_ids,
                "created_at": i.created_at.isoformat(),
            }
            for i in open_incidents
        ],
    }

    focused_device = _find_mentioned_device(db, question)
    if focused_device:
        since = utcnow() - timedelta(hours=6)
        recent_metrics = (
            db.query(NetworkMetric)
            .filter(NetworkMetric.device_id == focused_device.id, NetworkMetric.recorded_at >= since)
            .order_by(NetworkMetric.recorded_at.desc())
            .limit(20)
            .all()
        )
        device_incidents = [
            i for i in all_incidents if str(focused_device.id) in i.affected_device_ids.split(",")
        ]
        context["focused_device"] = {
            "id": focused_device.id,
            "name": focused_device.name,
            "ip_address": focused_device.ip_address,
            "status": focused_device.status.value,
            "latency_ms": focused_device.latency_ms,
            "packet_loss_pct": focused_device.packet_loss_pct,
            "last_seen": focused_device.last_seen.isoformat(),
            "recent_metrics_sample": [
                {
                    "recorded_at": m.recorded_at.isoformat(),
                    "latency_ms": m.latency_ms,
                    "packet_loss_pct": m.packet_loss_pct,
                    "is_reachable": m.is_reachable,
                }
                for m in recent_metrics
            ],
            "related_incidents": [
                {
                    "id": i.id,
                    "title": i.title,
                    "status": i.status.value,
                    "possible_cause": i.possible_cause,
                    "recommended_action": i.recommended_action,
                }
                for i in device_incidents
            ],
        }
    else:
        context["focused_device"] = None

    return context
