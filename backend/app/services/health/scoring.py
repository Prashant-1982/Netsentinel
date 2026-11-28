"""
Network Health Score calculation.

The score is intentionally simple and fully transparent - the API exposes
the breakdown (not just the final number) so the UI can show users exactly
how the score was derived. Nothing here is a black box.

Score bands:
    0-39   Critical
    40-59  Poor
    60-74  Fair
    75-89  Good
    90-100 Excellent
"""
from dataclasses import dataclass, field

from app.models.device import Device, DeviceStatus
from app.models.incident import Incident, IncidentSeverity, IncidentStatus

# Weights sum to 100. Documented here so nothing is hidden from the operator.
WEIGHT_AVAILABILITY = 40
WEIGHT_LATENCY = 20
WEIGHT_PACKET_LOSS = 20
WEIGHT_INCIDENTS = 20

INCIDENT_PENALTY = {
    IncidentSeverity.INFO: 0,
    IncidentSeverity.WARNING: 5,
    IncidentSeverity.HIGH: 12,
    IncidentSeverity.CRITICAL: 25,
}


@dataclass
class HealthBreakdown:
    availability_score: float
    latency_score: float
    packet_loss_score: float
    incident_score: float
    total_score: int
    label: str
    explanation: list[str] = field(default_factory=list)


def _label_for_score(score: int) -> str:
    if score >= 90:
        return "Excellent"
    if score >= 75:
        return "Good"
    if score >= 60:
        return "Fair"
    if score >= 40:
        return "Poor"
    return "Critical"


def calculate_health(devices: list[Device], open_incidents: list[Incident]) -> HealthBreakdown:
    explanation: list[str] = []

    # --- Availability: percentage of known devices currently online ---
    known_devices = [d for d in devices if d.status != DeviceStatus.UNKNOWN]
    if known_devices:
        online = sum(1 for d in known_devices if d.status == DeviceStatus.ONLINE)
        availability_ratio = online / len(known_devices)
    else:
        availability_ratio = 1.0  # no data yet -> don't penalize
    availability_score = availability_ratio * WEIGHT_AVAILABILITY
    explanation.append(
        f"Availability: {online if known_devices else 0}/{len(known_devices)} devices online "
        f"-> {availability_score:.1f}/{WEIGHT_AVAILABILITY} pts"
    )

    # --- Latency: average latency across devices with a reading ---
    latencies = [d.latency_ms for d in devices if d.latency_ms is not None]
    if latencies:
        avg_latency = sum(latencies) / len(latencies)
        # 0ms -> full score, 300ms+ -> zero score, linear in between
        latency_ratio = max(0.0, 1 - (avg_latency / 300))
    else:
        avg_latency = 0.0
        latency_ratio = 1.0
    latency_score = latency_ratio * WEIGHT_LATENCY
    explanation.append(f"Latency: avg {avg_latency:.0f}ms -> {latency_score:.1f}/{WEIGHT_LATENCY} pts")

    # --- Packet loss: average packet loss across devices with a reading ---
    losses = [d.packet_loss_pct for d in devices if d.packet_loss_pct is not None]
    if losses:
        avg_loss = sum(losses) / len(losses)
        loss_ratio = max(0.0, 1 - (avg_loss / 15))  # 15%+ average loss -> zero score
    else:
        avg_loss = 0.0
        loss_ratio = 1.0
    packet_loss_score = loss_ratio * WEIGHT_PACKET_LOSS
    explanation.append(f"Packet loss: avg {avg_loss:.1f}% -> {packet_loss_score:.1f}/{WEIGHT_PACKET_LOSS} pts")

    # --- Incidents: subtract penalty per open incident, floor at 0 ---
    penalty = sum(INCIDENT_PENALTY.get(inc.severity, 0) for inc in open_incidents)
    incident_score = max(0.0, WEIGHT_INCIDENTS - penalty)
    explanation.append(
        f"Incidents: {len(open_incidents)} open -> -{penalty} pts "
        f"(floor 0) => {incident_score:.1f}/{WEIGHT_INCIDENTS} pts"
    )

    total = round(availability_score + latency_score + packet_loss_score + incident_score)
    total = max(0, min(100, total))

    return HealthBreakdown(
        availability_score=round(availability_score, 1),
        latency_score=round(latency_score, 1),
        packet_loss_score=round(packet_loss_score, 1),
        incident_score=round(incident_score, 1),
        total_score=total,
        label=_label_for_score(total),
        explanation=explanation,
    )


def get_open_incidents(incidents: list[Incident]) -> list[Incident]:
    return [i for i in incidents if i.status != IncidentStatus.RESOLVED]
