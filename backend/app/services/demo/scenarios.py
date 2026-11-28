"""
Demo Mode.

Creates a small fixed pool of SIMULATED devices (Device.is_simulated=True,
on a dedicated 10.99.99.x range chosen to never collide with a real
network) so demo scenarios never touch or overwrite real discovered
devices. Every device, metric, and incident this module creates is
explicitly flagged is_simulated=True end to end, and the frontend must
show that clearly - see the Demo page's banner and the "DEMO" tags on
Devices/Incidents pages.

After changing device state, we immediately re-run incident detection and
record a health snapshot so the effect is visible right away in the UI,
instead of waiting for the next background monitoring cycle - the whole
point of Demo Mode is a reliable, on-demand presentation flow.
"""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.timeutils import utcnow
from app.models.device import Device, DeviceStatus
from app.models.health_snapshot import HealthSnapshot
from app.models.incident import Incident
from app.models.metric import NetworkMetric
from app.services.health.scoring import calculate_health, get_open_incidents
from app.services.incidents.detector import run_incident_detection

DEMO_SUBNET_PREFIX = "10.99.99."

DEMO_DEVICE_SEEDS = [
    {"name": "DEMO-PC-1", "ip": "10.99.99.11", "mac": "AA:BB:CC:00:00:01"},
    {"name": "DEMO-PC-2", "ip": "10.99.99.12", "mac": "AA:BB:CC:00:00:02"},
    {"name": "DEMO-Laptop-1", "ip": "10.99.99.13", "mac": "AA:BB:CC:00:00:03"},
    {"name": "DEMO-Phone-1", "ip": "10.99.99.14", "mac": "AA:BB:CC:00:00:04"},
    {"name": "DEMO-Phone-2", "ip": "10.99.99.15", "mac": "AA:BB:CC:00:00:05"},
]

SCENARIOS = {"normal", "high_latency", "packet_loss", "device_offline", "segment_failure"}


@dataclass
class ScenarioResult:
    scenario: str
    devices_affected: list[str]
    incidents_created: int
    incidents_resolved: int
    health_score: int


def ensure_demo_devices(db: Session) -> list[Device]:
    """Idempotent - creates the demo device pool once, reuses it on every later call."""
    existing = {d.ip_address: d for d in db.query(Device).filter(Device.is_simulated == True).all()}  # noqa: E712
    devices = []
    now = utcnow()
    for seed in DEMO_DEVICE_SEEDS:
        device = existing.get(seed["ip"])
        if device is None:
            device = Device(
                name=seed["name"],
                ip_address=seed["ip"],
                mac_address=seed["mac"],
                hostname=seed["name"].lower(),
                status=DeviceStatus.ONLINE,
                latency_ms=15.0,
                packet_loss_pct=0.0,
                is_simulated=True,
                first_seen=now,
                last_seen=now,
            )
            db.add(device)
        devices.append(device)
    db.commit()
    for d in devices:
        db.refresh(d)
    return devices


def _record_metric(db: Session, device: Device) -> None:
    db.add(
        NetworkMetric(
            device_id=device.id,
            latency_ms=device.latency_ms,
            packet_loss_pct=device.packet_loss_pct,
            is_reachable=device.status != DeviceStatus.OFFLINE,
            is_simulated=True,
        )
    )


def _finish(db: Session, scenario: str, affected_names: list[str]) -> ScenarioResult:
    incident_summary = run_incident_detection(db)

    devices = db.query(Device).all()
    open_incidents = get_open_incidents(db.query(Incident).all())
    breakdown = calculate_health(devices, open_incidents)
    db.add(
        HealthSnapshot(
            score=breakdown.total_score,
            label=breakdown.label,
            devices_online=sum(1 for d in devices if d.status.value == "online"),
            devices_offline=sum(1 for d in devices if d.status.value == "offline"),
            active_incidents=len(open_incidents),
        )
    )
    db.commit()

    return ScenarioResult(
        scenario=scenario,
        devices_affected=affected_names,
        incidents_created=incident_summary["created"],
        incidents_resolved=incident_summary["resolved"],
        health_score=breakdown.total_score,
    )


def run_scenario(db: Session, scenario: str) -> ScenarioResult:
    if scenario not in SCENARIOS:
        raise ValueError(f"Unknown scenario. Use one of {sorted(SCENARIOS)}")

    devices = ensure_demo_devices(db)
    affected: list[str] = []

    if scenario == "normal":
        for d in devices:
            d.status = DeviceStatus.ONLINE
            d.latency_ms = 12.0 + (devices.index(d) * 2)
            d.packet_loss_pct = 0.0
            d.last_seen = utcnow()
            _record_metric(db, d)
        affected = [d.name for d in devices]

    elif scenario == "high_latency":
        target = devices[0]
        target.status = DeviceStatus.WARNING
        target.latency_ms = 380.0
        target.packet_loss_pct = 0.0
        target.last_seen = utcnow()
        _record_metric(db, target)
        affected = [target.name]

    elif scenario == "packet_loss":
        target = devices[1]
        target.status = DeviceStatus.WARNING
        target.latency_ms = 60.0
        target.packet_loss_pct = 35.0
        target.last_seen = utcnow()
        _record_metric(db, target)
        affected = [target.name]

    elif scenario == "device_offline":
        target = devices[2]
        target.status = DeviceStatus.OFFLINE
        target.latency_ms = None
        target.packet_loss_pct = 100.0
        _record_metric(db, target)
        affected = [target.name]

    elif scenario == "segment_failure":
        # All demo devices share the same /24 (10.99.99.x), so knocking out
        # 3+ of them at once triggers the detector's subnet-correlation
        # logic into a single SEGMENT_FAILURE incident, same as it would
        # for a real shared-infrastructure failure.
        targets = devices[:3]
        for d in targets:
            d.status = DeviceStatus.OFFLINE
            d.latency_ms = None
            d.packet_loss_pct = 100.0
            _record_metric(db, d)
        affected = [d.name for d in targets]

    db.commit()
    return _finish(db, scenario, affected)
