from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.device import DeviceStatus


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    ip_address: str
    mac_address: str | None
    hostname: str | None
    vendor: str | None
    status: DeviceStatus
    latency_ms: float | None
    packet_loss_pct: float | None
    first_seen: datetime
    last_seen: datetime
    is_blocked: bool
    is_simulated: bool


class DeviceActionRequest(BaseModel):
    reason: str | None = None
