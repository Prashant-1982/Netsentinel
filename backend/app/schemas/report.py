from datetime import datetime

from pydantic import BaseModel


class ReportGenerateRequest(BaseModel):
    period: str = "24h"  # "24h" | "7d" | "30d"


class AffectedDeviceSummary(BaseModel):
    device_id: int
    name: str
    ip_address: str
    unreachable_samples: int


class ReportRead(BaseModel):
    id: int
    period_label: str
    period_start: datetime
    period_end: datetime
    generated_at: datetime
    generated_by: str

    total_devices: int
    avg_devices_online: float
    avg_devices_offline: float
    avg_latency_ms: float | None
    avg_packet_loss_pct: float | None
    health_score: int

    incidents_total: int
    incidents_critical: int
    incidents_high: int

    most_affected_devices: list[AffectedDeviceSummary]
    recommendations: list[str]
