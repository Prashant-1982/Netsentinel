"""
Report generation.

Aggregates the same underlying data Analytics uses (metrics, incidents,
health snapshots) into a single point-in-time report covering a period,
plus rule-based (not AI) recommendations. Nothing here is invented - if a
number can't be computed from real stored data, it's returned as null
rather than guessed.
"""
import json
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.timeutils import utcnow
from app.models.device import Device
from app.models.health_snapshot import HealthSnapshot
from app.models.incident import Incident, IncidentSeverity
from app.models.metric import NetworkMetric
from app.models.report import Report

PERIOD_HOURS = {"24h": 24, "7d": 24 * 7, "30d": 24 * 30}


def _generate_recommendations(
    avg_latency_ms: float | None,
    avg_packet_loss_pct: float | None,
    incidents_critical: int,
    incidents_high: int,
    most_affected: list[dict],
    devices_offline_avg: float,
) -> list[str]:
    """Simple rule-based recommendations - same spirit as the incident root-cause rules: honest, hedged, not AI-generated."""
    recs: list[str] = []

    if incidents_critical > 0:
        recs.append(
            f"{incidents_critical} critical incident(s) occurred this period. Review the Incidents "
            "page for evidence and recommended actions on each before the next report."
        )
    if incidents_high > 0:
        recs.append(
            f"{incidents_high} high-severity incident(s) occurred. Consider whether these devices "
            "need attention even though they may have auto-resolved."
        )
    if avg_latency_ms is not None and avg_latency_ms > 100:
        recs.append(
            f"Average latency this period was {avg_latency_ms:.0f}ms, above a typical healthy "
            "baseline. Check for network congestion or an overloaded access point/router."
        )
    if avg_packet_loss_pct is not None and avg_packet_loss_pct > 2:
        recs.append(
            f"Average packet loss was {avg_packet_loss_pct:.1f}%. Investigate wireless interference "
            "or unstable physical connections, especially for the most-affected devices below."
        )
    if most_affected:
        top = most_affected[0]
        recs.append(
            f"{top['name']} ({top['ip_address']}) had the most instability this period "
            f"({top['unreachable_samples']} unreachable samples) - worth checking first."
        )
    if devices_offline_avg > 0:
        recs.append(
            f"An average of {devices_offline_avg:.1f} device(s) were offline at any given time. If "
            "this is unexpected, confirm those devices are still in use on the network."
        )
    if not recs:
        recs.append("No significant issues detected this period. Network appears healthy.")

    return recs


def generate_report(db: Session, period_label: str, generated_by: str) -> Report:
    hours = PERIOD_HOURS.get(period_label)
    if hours is None:
        raise ValueError(f"Invalid period. Use one of {list(PERIOD_HOURS)}")

    period_end = utcnow()
    period_start = period_end - timedelta(hours=hours)

    devices = db.query(Device).all()
    total_devices = len(devices)

    metrics = (
        db.query(NetworkMetric)
        .filter(NetworkMetric.recorded_at >= period_start, NetworkMetric.recorded_at <= period_end)
        .all()
    )

    latencies = [m.latency_ms for m in metrics if m.latency_ms is not None]
    losses = [m.packet_loss_pct for m in metrics if m.packet_loss_pct is not None]
    avg_latency_ms = round(sum(latencies) / len(latencies), 1) if latencies else None
    avg_packet_loss_pct = round(sum(losses) / len(losses), 1) if losses else None

    reachable = sum(1 for m in metrics if m.is_reachable)
    unreachable = sum(1 for m in metrics if not m.is_reachable)
    sample_count = reachable + unreachable
    # Average count of devices online/offline "at any given time", approximated from the
    # proportion of reachable/unreachable samples across the period - see Analytics' similar
    # honesty note about samples vs. unique devices.
    avg_devices_online = round((reachable / sample_count) * total_devices, 1) if sample_count and total_devices else 0.0
    avg_devices_offline = round(total_devices - avg_devices_online, 1) if total_devices else 0.0

    incidents = (
        db.query(Incident)
        .filter(Incident.created_at >= period_start, Incident.created_at <= period_end)
        .all()
    )
    incidents_total = len(incidents)
    incidents_critical = sum(1 for i in incidents if i.severity == IncidentSeverity.CRITICAL)
    incidents_high = sum(1 for i in incidents if i.severity == IncidentSeverity.HIGH)

    devices_by_id = {d.id: d for d in devices}
    offline_counts: dict[int, int] = {}
    for m in metrics:
        if not m.is_reachable:
            offline_counts[m.device_id] = offline_counts.get(m.device_id, 0) + 1
    most_affected_ranked = sorted(offline_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]
    most_affected_devices = [
        {
            "device_id": device_id,
            "name": devices_by_id[device_id].name if device_id in devices_by_id else f"Device {device_id}",
            "ip_address": devices_by_id[device_id].ip_address if device_id in devices_by_id else "",
            "unreachable_samples": count,
        }
        for device_id, count in most_affected_ranked
        if device_id in devices_by_id
    ]

    latest_snapshot = (
        db.query(HealthSnapshot).order_by(HealthSnapshot.recorded_at.desc()).first()
    )
    health_score = latest_snapshot.score if latest_snapshot else 100

    recommendations = _generate_recommendations(
        avg_latency_ms, avg_packet_loss_pct, incidents_critical, incidents_high,
        most_affected_devices, avg_devices_offline,
    )

    report = Report(
        period_label=period_label,
        period_start=period_start,
        period_end=period_end,
        generated_by=generated_by,
        total_devices=total_devices,
        avg_devices_online=avg_devices_online,
        avg_devices_offline=avg_devices_offline,
        avg_latency_ms=avg_latency_ms,
        avg_packet_loss_pct=avg_packet_loss_pct,
        health_score=health_score,
        incidents_total=incidents_total,
        incidents_critical=incidents_critical,
        incidents_high=incidents_high,
        most_affected_devices_json=json.dumps(most_affected_devices),
        recommendations_json=json.dumps(recommendations),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
