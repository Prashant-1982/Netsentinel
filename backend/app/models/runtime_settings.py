from sqlalchemy import Float, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class RuntimeSettings(Base):
    """
    A single-row table holding admin-editable overrides for the settings
    the spec calls out as configurable (monitoring interval, latency/
    packet-loss thresholds). Any column left NULL falls back to the
    .env-driven default in app.core.config - so this table only needs to
    store what an admin has actually changed, not a full copy of config.

    Network range and AI/integration status are intentionally NOT stored
    here - they stay read-only in the Settings UI, since editing them has
    bigger safety/architecture implications than a threshold tweak.
    """

    __tablename__ = "runtime_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    monitor_interval_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latency_warning_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    latency_critical_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    packet_loss_warning_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    packet_loss_critical_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
