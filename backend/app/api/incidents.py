from app.core.timeutils import utcnow

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.audit_log import AuditLog
from app.models.device import Device
from app.models.incident import Incident, IncidentEvent, IncidentSeverity, IncidentStatus
from app.models.user import User
from app.schemas.incident import (
    AffectedDevice,
    IncidentActionRequest,
    IncidentDetail,
    IncidentEventRead,
    IncidentRead,
)

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


def _affected_devices(db: Session, incident: Incident) -> list[AffectedDevice]:
    ids = [int(i) for i in incident.affected_device_ids.split(",") if i]
    if not ids:
        return []
    devices = db.query(Device).filter(Device.id.in_(ids)).all()
    return [AffectedDevice(id=d.id, name=d.name, ip_address=d.ip_address) for d in devices]


def _to_read(db: Session, incident: Incident) -> IncidentRead:
    return IncidentRead(
        id=incident.id,
        incident_type=incident.incident_type,
        severity=incident.severity,
        status=incident.status,
        title=incident.title,
        description=incident.description,
        affected_devices=_affected_devices(db, incident),
        is_simulated=incident.is_simulated,
        created_at=incident.created_at,
        resolved_at=incident.resolved_at,
    )


@router.get("", response_model=list[IncidentRead])
def list_incidents(
    status: IncidentStatus | None = None,
    severity: IncidentSeverity | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Incident)
    if status is not None:
        query = query.filter(Incident.status == status)
    if severity is not None:
        query = query.filter(Incident.severity == severity)
    incidents = query.order_by(Incident.created_at.desc()).all()
    return [_to_read(db, i) for i in incidents]


@router.get("/{incident_id}", response_model=IncidentDetail)
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    base = _to_read(db, incident)
    events = (
        db.query(IncidentEvent)
        .filter(IncidentEvent.incident_id == incident_id)
        .order_by(IncidentEvent.created_at)
        .all()
    )
    return IncidentDetail(
        **base.model_dump(),
        observed_evidence=incident.observed_evidence,
        possible_cause=incident.possible_cause,
        recommended_action=incident.recommended_action,
        events=[
            IncidentEventRead(id=e.id, event_type=e.event_type, message=e.message, created_at=e.created_at)
            for e in events
        ],
    )


@router.post("/{incident_id}/acknowledge", response_model=IncidentRead)
def acknowledge_incident(
    incident_id: int,
    payload: IncidentActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.status == IncidentStatus.RESOLVED:
        raise HTTPException(status_code=400, detail="Cannot acknowledge a resolved incident")

    incident.status = IncidentStatus.ACKNOWLEDGED
    db.add(
        IncidentEvent(
            incident_id=incident.id,
            event_type="acknowledged",
            message=f"Acknowledged by {current_user.username}" + (f": {payload.reason}" if payload.reason else ""),
        )
    )
    db.add(AuditLog(actor=current_user.username, action="ACKNOWLEDGE_INCIDENT", target=str(incident.id), result="SUCCESS", reason=payload.reason))
    db.commit()
    return _to_read(db, incident)


@router.post("/{incident_id}/resolve", response_model=IncidentRead)
def resolve_incident(
    incident_id: int,
    payload: IncidentActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    incident.status = IncidentStatus.RESOLVED
    incident.resolved_at = utcnow()
    db.add(
        IncidentEvent(
            incident_id=incident.id,
            event_type="resolved",
            message=f"Manually resolved by {current_user.username}" + (f": {payload.reason}" if payload.reason else ""),
        )
    )
    db.add(AuditLog(actor=current_user.username, action="RESOLVE_INCIDENT", target=str(incident.id), result="SUCCESS", reason=payload.reason))
    db.commit()
    return _to_read(db, incident)
