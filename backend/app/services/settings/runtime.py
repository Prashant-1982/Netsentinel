"""
Runtime (admin-editable) settings.

Every service that needs monitoring interval or latency/packet-loss
thresholds should call get_effective_settings(db) instead of reading
app.core.config.get_settings() directly for those specific fields, so a
change made in the Settings page takes effect immediately - no backend
restart required.
"""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.runtime_settings import RuntimeSettings

# Sane bounds so a typo in the Settings form can't produce a nonsensical
# or DB-hammering configuration.
MIN_INTERVAL_SECONDS = 5
MAX_INTERVAL_SECONDS = 3600


@dataclass
class EffectiveSettings:
    monitor_interval_seconds: int
    latency_warning_ms: float
    latency_critical_ms: float
    packet_loss_warning_pct: float
    packet_loss_critical_pct: float


def _get_or_create_row(db: Session) -> RuntimeSettings:
    row = db.query(RuntimeSettings).first()
    if row is None:
        row = RuntimeSettings()
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def get_effective_settings(db: Session) -> EffectiveSettings:
    defaults = get_settings()
    row = db.query(RuntimeSettings).first()

    return EffectiveSettings(
        monitor_interval_seconds=(row.monitor_interval_seconds if row and row.monitor_interval_seconds is not None else defaults.MONITOR_INTERVAL_SECONDS),
        latency_warning_ms=(row.latency_warning_ms if row and row.latency_warning_ms is not None else defaults.LATENCY_WARNING_MS),
        latency_critical_ms=(row.latency_critical_ms if row and row.latency_critical_ms is not None else defaults.LATENCY_CRITICAL_MS),
        packet_loss_warning_pct=(row.packet_loss_warning_pct if row and row.packet_loss_warning_pct is not None else defaults.PACKET_LOSS_WARNING_PCT),
        packet_loss_critical_pct=(row.packet_loss_critical_pct if row and row.packet_loss_critical_pct is not None else defaults.PACKET_LOSS_CRITICAL_PCT),
    )


def update_runtime_settings(
    db: Session,
    monitor_interval_seconds: int | None = None,
    latency_warning_ms: float | None = None,
    latency_critical_ms: float | None = None,
    packet_loss_warning_pct: float | None = None,
    packet_loss_critical_pct: float | None = None,
) -> EffectiveSettings:
    if monitor_interval_seconds is not None:
        if not (MIN_INTERVAL_SECONDS <= monitor_interval_seconds <= MAX_INTERVAL_SECONDS):
            raise ValueError(f"monitor_interval_seconds must be between {MIN_INTERVAL_SECONDS} and {MAX_INTERVAL_SECONDS}")
    for name, value in [
        ("latency_warning_ms", latency_warning_ms),
        ("latency_critical_ms", latency_critical_ms),
        ("packet_loss_warning_pct", packet_loss_warning_pct),
        ("packet_loss_critical_pct", packet_loss_critical_pct),
    ]:
        if value is not None and value < 0:
            raise ValueError(f"{name} cannot be negative")

    row = _get_or_create_row(db)
    if monitor_interval_seconds is not None:
        row.monitor_interval_seconds = monitor_interval_seconds
    if latency_warning_ms is not None:
        row.latency_warning_ms = latency_warning_ms
    if latency_critical_ms is not None:
        row.latency_critical_ms = latency_critical_ms
    if packet_loss_warning_pct is not None:
        row.packet_loss_warning_pct = packet_loss_warning_pct
    if packet_loss_critical_pct is not None:
        row.packet_loss_critical_pct = packet_loss_critical_pct

    db.commit()
    return get_effective_settings(db)
