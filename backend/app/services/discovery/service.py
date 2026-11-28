"""
Discovery orchestration service.

Runs a ping sweep + ARP lookup against a target CIDR range and reconciles
the results with the Device table: new hosts are inserted, known hosts are
updated (status/latency/last_seen), and hosts that didn't respond this
round are marked OFFLINE rather than deleted (we don't want a single missed
ping to erase device history).
"""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.timeutils import utcnow
from app.models.device import Device, DeviceStatus
from app.models.metric import NetworkMetric
from app.services.discovery.interfaces import detect_local_interfaces
from app.services.discovery.scanner import ping_sweep, read_arp_table, resolve_hostname


@dataclass
class DiscoverySummary:
    network_scanned: str
    hosts_checked: int
    devices_online: int
    new_devices: int
    updated_devices: int
    devices_marked_offline: int


def resolve_target_network() -> str:
    """
    Picks which CIDR range to scan: prefer an auto-detected local interface,
    fall back to the operator-configured NETWORK_RANGE from settings.
    """
    settings = get_settings()
    detected = detect_local_interfaces()
    if detected:
        # Prefer a private (RFC1918) network if multiple interfaces exist.
        for iface in detected:
            if iface.network_cidr.startswith(("192.168.", "10.", "172.")):
                return iface.network_cidr
        return detected[0].network_cidr
    return settings.NETWORK_RANGE


def run_discovery(db: Session, network_cidr: str | None = None) -> DiscoverySummary:
    target = network_cidr or resolve_target_network()

    ping_results = ping_sweep(target)
    arp_table = read_arp_table()

    now = utcnow()
    new_count = 0
    updated_count = 0
    online_count = 0

    seen_ips = {r.ip_address for r in ping_results}

    for result in ping_results:
        device = db.query(Device).filter(Device.ip_address == result.ip_address).first()
        mac = arp_table.get(result.ip_address)

        if result.reachable:
            online_count += 1
            status = DeviceStatus.ONLINE
        else:
            status = DeviceStatus.OFFLINE

        if device is None:
            hostname = resolve_hostname(result.ip_address) if result.reachable else None
            device = Device(
                name=hostname or result.ip_address,
                ip_address=result.ip_address,
                mac_address=mac,
                hostname=hostname,
                status=status,
                latency_ms=result.latency_ms,
                packet_loss_pct=0.0 if result.reachable else 100.0,
                first_seen=now,
                last_seen=now,
            )
            db.add(device)
            new_count += 1
        else:
            device.status = status
            device.latency_ms = result.latency_ms
            device.packet_loss_pct = 0.0 if result.reachable else 100.0
            if mac:
                device.mac_address = mac
            if result.reachable:
                device.last_seen = now
            updated_count += 1

        db.flush()  # ensure device.id is populated before creating the metric row
        db.add(
            NetworkMetric(
                device_id=device.id,
                latency_ms=result.latency_ms,
                packet_loss_pct=0.0 if result.reachable else 100.0,
                is_reachable=result.reachable,
                recorded_at=now,
            )
        )

    # Mark previously-known devices that weren't in this scan's range as
    # offline too, rather than silently leaving stale "online" status.
    # Simulated (demo) devices are excluded - they don't exist on the real
    # network being scanned, so this logic would otherwise incorrectly
    # mark every demo device offline on the very next monitoring cycle.
    marked_offline = 0
    stale_devices = (
        db.query(Device)
        .filter(
            Device.status == DeviceStatus.ONLINE,
            ~Device.ip_address.in_(seen_ips),
            Device.is_simulated == False,  # noqa: E712
        )
        .all()
    )
    for device in stale_devices:
        device.status = DeviceStatus.OFFLINE
        marked_offline += 1

    db.commit()

    return DiscoverySummary(
        network_scanned=target,
        hosts_checked=len(ping_results),
        devices_online=online_count,
        new_devices=new_count,
        updated_devices=updated_count,
        devices_marked_offline=marked_offline,
    )
