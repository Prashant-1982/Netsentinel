from datetime import datetime

from app.core.timeutils import utcnow

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class NetworkMetric(Base):
    """A single point-in-time measurement for one device."""

    __tablename__ = "network_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)

    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    packet_loss_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_reachable: Mapped[bool] = mapped_column(Boolean, default=True)

    is_simulated: Mapped[bool] = mapped_column(default=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: utcnow(), index=True
    )

    device = relationship("Device", back_populates="metrics")
