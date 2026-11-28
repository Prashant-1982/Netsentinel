from datetime import datetime

from pydantic import BaseModel


class MetricPoint(BaseModel):
    recorded_at: datetime
    latency_ms: float | None
    packet_loss_pct: float | None
    is_reachable: bool


class MetricSummary(BaseModel):
    device_id: int
    range: str
    points: list[MetricPoint]

    current_latency_ms: float | None
    avg_latency_ms: float | None
    min_latency_ms: float | None
    max_latency_ms: float | None

    current_packet_loss_pct: float | None
    avg_packet_loss_pct: float | None
