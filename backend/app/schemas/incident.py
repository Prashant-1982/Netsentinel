from datetime import datetime

from pydantic import BaseModel

from app.models.incident import IncidentSeverity, IncidentStatus, IncidentType


class AffectedDevice(BaseModel):
    id: int
    name: str
    ip_address: str


class IncidentEventRead(BaseModel):
    id: int
    event_type: str
    message: str
    created_at: datetime


class IncidentRead(BaseModel):
    id: int
    incident_type: IncidentType
    severity: IncidentSeverity
    status: IncidentStatus
    title: str
    description: str
    affected_devices: list[AffectedDevice]
    is_simulated: bool
    created_at: datetime
    resolved_at: datetime | None


class IncidentDetail(IncidentRead):
    observed_evidence: str
    possible_cause: str
    recommended_action: str
    events: list[IncidentEventRead]


class IncidentActionRequest(BaseModel):
    reason: str | None = None
