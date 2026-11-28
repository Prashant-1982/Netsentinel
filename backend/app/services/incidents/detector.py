"""
Incident detection engine.

Runs after every monitoring cycle. Logic, in order:
  1. Find every device currently unhealthy (offline / high latency / high
     packet loss) against the configured thresholds.
  2. Group unhealthy devices by subnet (/24). If 2+ devices in the same
     subnet are unhealthy at once, that's treated as one segment-level
     incident (a single shared cause is more likely than coincidence).
  3. Remaining unhealthy devices each get their own device-specific
     incident.
  4. Any previously-open incident whose device(s) are healthy again gets
     auto-resolved, with a timeline event recorded.

We never create a duplicate open incident for the same device+problem -
if one is already open, it's left alone (not spammed) until it resolves.
"""
import ipaddress
from app.core.timeutils import utcnow

from sqlalchemy.orm import Session

from app.models.device import Device, DeviceStatus
from app.models.incident import Incident, IncidentEvent, IncidentSeverity, IncidentStatus, IncidentType
from app.services.incidents.rules import (
    analyze_congestion,
    analyze_device_specific,
    analyze_segment_failure,
    severity_for_latency,
    severity_for_packet_loss,
)
from app.services.settings.runtime import get_effective_settings


def _subnet_for(ip_address: str) -> str | None:
    try:
        return str(ipaddress.ip_network(f"{ip_address}/24", strict=False))
    except ValueError:
        return None


def _find_open_incident(db: Session, incident_type: IncidentType, device_id: int) -> Incident | None:
    device_id_str = str(device_id)
    candidates = (
        db.query(Incident)
        .filter(Incident.incident_type == incident_type, Incident.status != IncidentStatus.RESOLVED)
        .all()
    )
    for incident in candidates:
        if device_id_str in incident.affected_device_ids.split(","):
            return incident
    return None


def _create_incident(
    db: Session,
    incident_type: IncidentType,
    severity: IncidentSeverity,
    title: str,
    description: str,
    device_ids: list[int],
    observed_evidence: str,
    possible_cause: str,
    recommended_action: str,
) -> Incident:
    # An incident is flagged simulated if ANY affected device is a demo
    # device - so the UI can clearly label it, per the "simulated data
    # must be clearly identified" requirement.
    is_simulated = (
        db.query(Device).filter(Device.id.in_(device_ids), Device.is_simulated == True).first()  # noqa: E712
        is not None
    )

    incident = Incident(
        incident_type=incident_type,
        severity=severity,
        status=IncidentStatus.OPEN,
        title=title,
        description=description,
        affected_device_ids=",".join(str(i) for i in device_ids),
        observed_evidence=observed_evidence,
        possible_cause=possible_cause,
        recommended_action=recommended_action,
        is_simulated=is_simulated,
    )
    db.add(incident)
    db.flush()
    db.add(
        IncidentEvent(
            incident_id=incident.id,
            event_type="created",
            message=f"Incident automatically detected: {title}",
        )
    )
    return incident


def run_incident_detection(db: Session) -> dict:
    settings = get_effective_settings(db)
    devices = db.query(Device).all()

    unhealthy: list[tuple[Device, IncidentType, IncidentSeverity, str]] = []

    for device in devices:
        if device.status == DeviceStatus.OFFLINE:
            unhealthy.append((device, IncidentType.DEVICE_OFFLINE, IncidentSeverity.HIGH, "unreachable"))
            continue

        has_latency_issue = device.latency_ms is not None and device.latency_ms >= settings.latency_warning_ms
        has_loss_issue = (
            device.packet_loss_pct is not None and device.packet_loss_pct >= settings.packet_loss_warning_pct
        )

        if has_latency_issue and has_loss_issue:
            severity = max(
                severity_for_latency(device.latency_ms, settings.latency_warning_ms, settings.latency_critical_ms),
                severity_for_packet_loss(
                    device.packet_loss_pct, settings.packet_loss_warning_pct, settings.packet_loss_critical_pct
                ),
                key=lambda s: list(IncidentSeverity).index(s),
            )
            unhealthy.append((device, IncidentType.PACKET_LOSS, severity, "congestion"))
        elif has_latency_issue:
            severity = severity_for_latency(device.latency_ms, settings.latency_warning_ms, settings.latency_critical_ms)
            unhealthy.append((device, IncidentType.HIGH_LATENCY, severity, "latency"))
        elif has_loss_issue:
            severity = severity_for_packet_loss(
                device.packet_loss_pct, settings.packet_loss_warning_pct, settings.packet_loss_critical_pct
            )
            unhealthy.append((device, IncidentType.PACKET_LOSS, severity, "loss"))

    # --- Group by subnet for segment-level correlation ---
    by_subnet: dict[str, list[Device]] = {}
    for device, _, _, _ in unhealthy:
        subnet = _subnet_for(device.ip_address)
        if subnet:
            by_subnet.setdefault(subnet, []).append(device)

    handled_device_ids: set[int] = set()
    created = 0

    for subnet, devices_in_subnet in by_subnet.items():
        if len(devices_in_subnet) < 2:
            continue
        device_ids = [d.id for d in devices_in_subnet]
        existing = (
            db.query(Incident)
            .filter(
                Incident.incident_type == IncidentType.SEGMENT_FAILURE,
                Incident.status != IncidentStatus.RESOLVED,
                Incident.affected_device_ids == ",".join(str(i) for i in device_ids),
            )
            .first()
        )
        if existing:
            handled_device_ids.update(device_ids)
            continue

        analysis = analyze_segment_failure(len(devices_in_subnet), subnet)
        evidence = "; ".join(
            f"{d.name} ({d.ip_address}): status={d.status.value}, latency={d.latency_ms}ms, "
            f"loss={d.packet_loss_pct}%"
            for d in devices_in_subnet
        )
        _create_incident(
            db,
            incident_type=IncidentType.SEGMENT_FAILURE,
            severity=IncidentSeverity.CRITICAL,
            title=f"Multiple devices affected on {subnet}",
            description=f"{len(devices_in_subnet)} devices on {subnet} became unhealthy at the same time.",
            device_ids=device_ids,
            observed_evidence=evidence,
            possible_cause=analysis.possible_cause,
            recommended_action=analysis.recommended_action,
        )
        handled_device_ids.update(device_ids)
        created += 1

    # --- Remaining unhealthy devices get individual incidents ---
    for device, incident_type, severity, reason in unhealthy:
        if device.id in handled_device_ids:
            continue
        if _find_open_incident(db, incident_type, device.id) is not None:
            continue  # already tracked, don't spam duplicate incidents

        if reason == "unreachable":
            metric_value = "unreachable"
            evidence = f"{device.name} ({device.ip_address}) did not respond to ping."
            analysis = analyze_device_specific(incident_type, metric_value)
            title = f"{device.name} is offline"
            description = "Device has become unreachable."
        elif reason == "congestion":
            evidence = (
                f"{device.name} ({device.ip_address}): latency={device.latency_ms}ms, "
                f"packet loss={device.packet_loss_pct}%"
            )
            analysis = analyze_congestion(device.latency_ms, device.packet_loss_pct)
            title = f"High latency and packet loss on {device.name}"
            description = "Latency and packet loss have both exceeded threshold simultaneously."
        elif incident_type == IncidentType.HIGH_LATENCY:
            metric_value = f"{device.latency_ms:.0f}ms"
            evidence = f"{device.name} ({device.ip_address}): latency={device.latency_ms}ms"
            analysis = analyze_device_specific(incident_type, metric_value)
            title = f"High latency on {device.name}"
            description = "Latency has remained above threshold."
        else:
            metric_value = f"{device.packet_loss_pct:.1f}%"
            evidence = f"{device.name} ({device.ip_address}): packet loss={device.packet_loss_pct}%"
            analysis = analyze_device_specific(incident_type, metric_value)
            title = f"Packet loss on {device.name}"
            description = "Packet loss has exceeded threshold."

        _create_incident(
            db,
            incident_type=incident_type,
            severity=severity,
            title=title,
            description=description,
            device_ids=[device.id],
            observed_evidence=evidence,
            possible_cause=analysis.possible_cause,
            recommended_action=analysis.recommended_action,
        )
        created += 1

    # --- Auto-resolve incidents whose devices are healthy again ---
    unhealthy_device_ids = {d.id for d, _, _, _ in unhealthy}
    open_incidents = db.query(Incident).filter(Incident.status != IncidentStatus.RESOLVED).all()
    resolved = 0
    for incident in open_incidents:
        affected_ids = {int(i) for i in incident.affected_device_ids.split(",") if i}
        if not affected_ids.isdisjoint(unhealthy_device_ids):
            continue  # at least one affected device is still unhealthy
        incident.status = IncidentStatus.RESOLVED
        incident.resolved_at = utcnow()
        db.add(
            IncidentEvent(
                incident_id=incident.id,
                event_type="resolved",
                message="Automatically resolved: affected device(s) returned to healthy status.",
            )
        )
        resolved += 1

    db.commit()
    return {"created": created, "resolved": resolved, "currently_unhealthy": len(unhealthy)}
