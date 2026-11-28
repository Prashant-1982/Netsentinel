"""
Analytics endpoints.

Everything here reads from data that's already being recorded by the
monitoring/incident-detection services (Phases 3 and 5) - no new
background jobs, just aggregation queries. Buckets are computed in Python
rather than raw SQL date-truncation so this stays portable across SQLite
and (later) PostgreSQL without database-specific syntax.
"""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.timeutils import utcnow
from app.database.session import get_db
from app.models.device import Device
from app.models.health_snapshot import HealthSnapshot
from app.models.incident import Incident
from app.models.metric import NetworkMetric
from app.models.user import User


router = APIRouter(
    prefix="/api/analytics",
    tags=["analytics"],
)


RANGE_HOURS = {
    "1h": 1,
    "6h": 6,
    "24h": 24,
    "7d": 24 * 7,
    "30d": 24 * 30,
}

BUCKET_COUNT = 24


def _bucket_edges(
    since: datetime,
    until: datetime,
    count: int,
) -> list[datetime]:
    step = (until - since) / count
    return [since + step * i for i in range(count + 1)]


def _bucket_index(
    ts: datetime,
    edges: list[datetime],
) -> int:
    count = len(edges) - 1

    span = (edges[-1] - edges[0]).total_seconds() or 1

    idx = int(
        (ts - edges[0]).total_seconds()
        / span
        * count
    )

    return min(max(idx, 0), count - 1)


@router.get("/summary")
def get_analytics_summary(
    range_: str = Query(
        default="24h",
        alias="range",
        description="One of: 1h, 6h, 24h, 7d, 30d",
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # ---------------------------------------------------------
    # Validate requested time range
    # ---------------------------------------------------------

    hours = RANGE_HOURS.get(range_)

    if hours is None:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Invalid range. "
                f"Use one of {list(RANGE_HOURS)}"
            ),
        )

    # ---------------------------------------------------------
    # Calculate time window and buckets
    # ---------------------------------------------------------

    until = utcnow()
    since = until - timedelta(hours=hours)

    edges = _bucket_edges(
        since,
        until,
        BUCKET_COUNT,
    )

    bucket_labels = [
        edges[i]
        for i in range(BUCKET_COUNT)
    ]

    # ---------------------------------------------------------
    # Health history
    # ---------------------------------------------------------

    snapshots = (
        db.query(HealthSnapshot)
        .filter(
            HealthSnapshot.recorded_at >= since
        )
        .order_by(
            HealthSnapshot.recorded_at
        )
        .all()
    )

    health_history = [
        {
            "recorded_at": snapshot.recorded_at,
            "score": snapshot.score,
        }
        for snapshot in snapshots
    ]

    # ---------------------------------------------------------
    # Network metrics
    # ---------------------------------------------------------

    metrics = (
        db.query(NetworkMetric)
        .filter(
            NetworkMetric.recorded_at >= since
        )
        .order_by(
            NetworkMetric.recorded_at
        )
        .all()
    )

    latency_sums = [0.0] * BUCKET_COUNT
    latency_counts = [0] * BUCKET_COUNT

    loss_sums = [0.0] * BUCKET_COUNT
    loss_counts = [0] * BUCKET_COUNT

    reachable_counts = [0] * BUCKET_COUNT
    unreachable_counts = [0] * BUCKET_COUNT

    # Per-device statistics
    device_offline_samples: dict[int, int] = {}
    device_latency_sum: dict[int, float] = {}
    device_latency_count: dict[int, int] = {}

    # ---------------------------------------------------------
    # Process metrics
    # ---------------------------------------------------------

    for metric in metrics:
        idx = _bucket_index(
            metric.recorded_at,
            edges,
        )

        # Latency
        if metric.latency_ms is not None:
            latency_sums[idx] += metric.latency_ms
            latency_counts[idx] += 1

            device_latency_sum[metric.device_id] = (
                device_latency_sum.get(
                    metric.device_id,
                    0.0,
                )
                + metric.latency_ms
            )

            device_latency_count[metric.device_id] = (
                device_latency_count.get(
                    metric.device_id,
                    0,
                )
                + 1
            )

        # Packet loss
        if metric.packet_loss_pct is not None:
            loss_sums[idx] += metric.packet_loss_pct
            loss_counts[idx] += 1

        # Reachability
        if metric.is_reachable:
            reachable_counts[idx] += 1
        else:
            unreachable_counts[idx] += 1

            device_offline_samples[metric.device_id] = (
                device_offline_samples.get(
                    metric.device_id,
                    0,
                )
                + 1
            )

    # ---------------------------------------------------------
    # Latency time series
    # ---------------------------------------------------------

    latency_series = [
        {
            "bucket_time": bucket_labels[i],
            "avg_latency_ms": (
                round(
                    latency_sums[i]
                    / latency_counts[i],
                    1,
                )
                if latency_counts[i]
                else None
            ),
        }
        for i in range(BUCKET_COUNT)
    ]

    # ---------------------------------------------------------
    # Packet loss time series
    # ---------------------------------------------------------

    packet_loss_series = [
        {
            "bucket_time": bucket_labels[i],
            "avg_packet_loss_pct": (
                round(
                    loss_sums[i]
                    / loss_counts[i],
                    1,
                )
                if loss_counts[i]
                else None
            ),
        }
        for i in range(BUCKET_COUNT)
    ]

    # ---------------------------------------------------------
    # Device status time series
    # ---------------------------------------------------------

    device_status_series = [
        {
            "bucket_time": bucket_labels[i],
            "reachable_samples": reachable_counts[i],
            "unreachable_samples": unreachable_counts[i],
        }
        for i in range(BUCKET_COUNT)
    ]

    # ---------------------------------------------------------
    # Incidents over time
    # ---------------------------------------------------------

    incidents = (
        db.query(Incident)
        .filter(
            Incident.created_at >= since
        )
        .all()
    )

    incident_counts = [0] * BUCKET_COUNT

    for incident in incidents:
        idx = _bucket_index(
            incident.created_at,
            edges,
        )

        incident_counts[idx] += 1

    incidents_series = [
        {
            "bucket_time": bucket_labels[i],
            "count": incident_counts[i],
        }
        for i in range(BUCKET_COUNT)
    ]

    # ---------------------------------------------------------
    # Load devices
    # ---------------------------------------------------------

    devices_by_id = {
        device.id: device
        for device in db.query(Device).all()
    }

    # ---------------------------------------------------------
    # Most unstable devices
    # ---------------------------------------------------------

    unstable = sorted(
        device_offline_samples.items(),
        key=lambda item: item[1],
        reverse=True,
    )[:5]

    unstable_devices = [
        {
            "device_id": device_id,
            "name": (
                devices_by_id[device_id].name
                if device_id in devices_by_id
                else f"Device {device_id}"
            ),
            "ip_address": (
                devices_by_id[device_id].ip_address
                if device_id in devices_by_id
                else ""
            ),
            "unreachable_samples": count,
        }
        for device_id, count in unstable
        if device_id in devices_by_id
    ]

    # ---------------------------------------------------------
    # Average latency per device
    # ---------------------------------------------------------

    avg_latency_by_device = {
        device_id: (
            device_latency_sum[device_id]
            / device_latency_count[device_id]
        )
        for device_id in device_latency_sum
        if device_latency_count.get(device_id)
    }

    # ---------------------------------------------------------
    # Highest latency devices
    # ---------------------------------------------------------

    highest_latency = sorted(
        avg_latency_by_device.items(),
        key=lambda item: item[1],
        reverse=True,
    )[:5]

    highest_latency_devices = [
        {
            "device_id": device_id,
            "name": (
                devices_by_id[device_id].name
                if device_id in devices_by_id
                else f"Device {device_id}"
            ),
            "ip_address": (
                devices_by_id[device_id].ip_address
                if device_id in devices_by_id
                else ""
            ),
            "avg_latency_ms": round(
                avg_latency,
                1,
            ),
        }
        for device_id, avg_latency in highest_latency
        if device_id in devices_by_id
    ]

    # ---------------------------------------------------------
    # Final response
    # ---------------------------------------------------------

    return {
        "range": range_,
        "since": since,
        "until": until,
        "health_history": health_history,
        "latency_series": latency_series,
        "packet_loss_series": packet_loss_series,
        "device_status_series": device_status_series,
        "incidents_series": incidents_series,
        "unstable_devices": unstable_devices,
        "highest_latency_devices": highest_latency_devices,
        "sample_count": len(metrics),
    }