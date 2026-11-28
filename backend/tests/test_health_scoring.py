"""
Unit tests for the health scoring engine. These test pure logic and don't
require the database or FastAPI app, so they'll run even before the rest
of the stack (SQLAlchemy models, etc.) is exercised end-to-end.
"""
from app.models.device import Device, DeviceStatus
from app.models.incident import Incident, IncidentSeverity, IncidentStatus, IncidentType
from app.services.health.scoring import calculate_health


def make_device(status=DeviceStatus.ONLINE, latency=20.0, loss=0.0) -> Device:
    return Device(
        name="test", ip_address="10.0.0.1", status=status, latency_ms=latency, packet_loss_pct=loss
    )


def test_perfect_network_scores_100():
    devices = [make_device() for _ in range(5)]
    breakdown = calculate_health(devices, [])
    assert breakdown.total_score == 100
    assert breakdown.label == "Excellent"


def test_all_devices_offline_tanks_availability():
    devices = [make_device(status=DeviceStatus.OFFLINE, latency=None, loss=None) for _ in range(3)]
    breakdown = calculate_health(devices, [])
    assert breakdown.availability_score == 0


def test_critical_incident_applies_large_penalty():
    devices = [make_device()]
    incident = Incident(
        incident_type=IncidentType.PACKET_LOSS,
        severity=IncidentSeverity.CRITICAL,
        status=IncidentStatus.OPEN,
        title="test",
        description="test",
        observed_evidence="test",
        possible_cause="test",
        recommended_action="test",
    )
    breakdown = calculate_health(devices, [incident])
    assert breakdown.incident_score == 0  # 25pt penalty exceeds the 20pt weight, floors at 0


def test_no_data_does_not_crash_and_does_not_over_penalize():
    breakdown = calculate_health([], [])
    assert breakdown.total_score == 100
