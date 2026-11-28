from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.audit_log import AuditLog
from app.models.device import Device, DeviceStatus
from app.models.metric import NetworkMetric
from app.models.user import User
from app.services.settings.runtime import get_effective_settings
from app.core.timeutils import utcnow
from app.schemas.device import DeviceActionRequest, DeviceRead
from app.schemas.metric import MetricPoint, MetricSummary
from app.services.management.controller import get_active_controller

router = APIRouter(prefix="/api/devices", tags=["devices"])

TIME_RANGES = {
    "1h": timedelta(hours=1),
    "6h": timedelta(hours=6),
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
}


@router.get("", response_model=list[DeviceRead])
def list_devices(
    db: Session = Depends(get_db),
    status: DeviceStatus | None = None,
    search: str | None = Query(default=None, description="Matches name, IP, or MAC"),
    high_latency: bool = False,
    packet_loss: bool = False,
) -> list[Device]:
    """
    Supports the Device Table's filter bar: status buckets (Online/Offline/
    Warning), free-text search across name/IP/MAC, and two threshold
    toggles (high latency, packet loss) driven by the same settings used
    by the health-scoring and incident-detection engines.
    """
    settings = get_effective_settings(db)
    query = db.query(Device)

    if status is not None:
        query = query.filter(Device.status == status)

    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(Device.name.ilike(like), Device.ip_address.ilike(like), Device.mac_address.ilike(like))
        )

    if high_latency:
        query = query.filter(Device.latency_ms >= settings.latency_warning_ms)

    if packet_loss:
        query = query.filter(Device.packet_loss_pct >= settings.packet_loss_warning_pct)

    return query.order_by(Device.ip_address).all()


@router.get("/{device_id}", response_model=DeviceRead)
def get_device(device_id: int, db: Session = Depends(get_db)) -> Device:
    device = db.get(Device, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@router.get("/{device_id}/metrics", response_model=MetricSummary)
def get_device_metrics(
    device_id: int,
    range_: str = Query(default="24h", alias="range", description="One of: 1h, 6h, 24h, 7d"),
    db: Session = Depends(get_db),
) -> MetricSummary:
    device = db.get(Device, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    delta = TIME_RANGES.get(range_)
    if delta is None:
        raise HTTPException(status_code=400, detail=f"Invalid range. Use one of {list(TIME_RANGES)}")

    since = utcnow() - delta
    points = (
        db.query(NetworkMetric)
        .filter(NetworkMetric.device_id == device_id, NetworkMetric.recorded_at >= since)
        .order_by(NetworkMetric.recorded_at)
        .all()
    )

    latencies = [p.latency_ms for p in points if p.latency_ms is not None]
    losses = [p.packet_loss_pct for p in points if p.packet_loss_pct is not None]

    return MetricSummary(
        device_id=device_id,
        range=range_,
        points=[
            MetricPoint(
                recorded_at=p.recorded_at,
                latency_ms=p.latency_ms,
                packet_loss_pct=p.packet_loss_pct,
                is_reachable=p.is_reachable,
            )
            for p in points
        ],
        current_latency_ms=device.latency_ms,
        avg_latency_ms=round(sum(latencies) / len(latencies), 1) if latencies else None,
        min_latency_ms=min(latencies) if latencies else None,
        max_latency_ms=max(latencies) if latencies else None,
        current_packet_loss_pct=device.packet_loss_pct,
        avg_packet_loss_pct=round(sum(losses) / len(losses), 1) if losses else None,
    )


def _record_audit(db: Session, actor: str, action: str, target: str, result: str, reason: str | None):
    db.add(AuditLog(actor=actor, action=action, target=target, result=result, reason=reason))
    db.commit()


@router.post("/{device_id}/block")
def block_device(
    device_id: int,
    payload: DeviceActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = db.get(Device, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    controller = get_active_controller()
    result = controller.block_device(device.ip_address, device.mac_address)

    if result.success:
        device.is_blocked = True
        db.commit()

    _record_audit(
        db,
        actor=current_user.username,
        action="BLOCK_DEVICE",
        target=device.ip_address,
        result="SIMULATED SUCCESS" if result.simulated else ("SUCCESS" if result.success else "FAILED"),
        reason=payload.reason,
    )
    return {"success": result.success, "simulated": result.simulated, "message": result.message}


@router.post("/{device_id}/unblock")
def unblock_device(
    device_id: int,
    payload: DeviceActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = db.get(Device, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    controller = get_active_controller()
    result = controller.unblock_device(device.ip_address, device.mac_address)

    if result.success:
        device.is_blocked = False
        db.commit()

    _record_audit(
        db,
        actor=current_user.username,
        action="UNBLOCK_DEVICE",
        target=device.ip_address,
        result="SIMULATED SUCCESS" if result.simulated else ("SUCCESS" if result.success else "FAILED"),
        reason=payload.reason,
    )
    return {"success": result.success, "simulated": result.simulated, "message": result.message}


@router.post("/{device_id}/disconnect")
def disconnect_device(
    device_id: int,
    payload: DeviceActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    A one-time forced disconnect - unlike block/unblock, this doesn't set
    any persistent state on the device (is_blocked is untouched). If the
    device is still on the network, the next monitoring cycle will simply
    see it as reachable again. Real enforcement still depends entirely on
    which NetworkController is active - see services/management/controller.py.
    """
    device = db.get(Device, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    controller = get_active_controller()
    result = controller.disconnect_device(device.ip_address, device.mac_address)

    _record_audit(
        db,
        actor=current_user.username,
        action="DISCONNECT_DEVICE",
        target=device.ip_address,
        result="SIMULATED SUCCESS" if result.simulated else ("SUCCESS" if result.success else "FAILED"),
        reason=payload.reason,
    )
    return {"success": result.success, "simulated": result.simulated, "message": result.message}
