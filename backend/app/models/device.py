import enum
from datetime import datetime

from app.core.timeutils import utcnow

from sqlalchemy import DateTime, Enum, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class DeviceStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    WARNING = "warning"
    UNKNOWN = "unknown"


class Device(Base):
    """
    A device discovered on the authorized network.

    NOTE ON IDENTITY: MAC addresses are NOT guaranteed to be stable identifiers.
    Many modern phones/laptops randomize their MAC address per network or over
    time, so the same physical device may appear as a "new" device after a
    MAC rotation. We surface this honestly in the UI rather than pretending
    device identity is perfectly tracked.
    """

    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False, default="Unknown Device")
    ip_address: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    mac_address: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    hostname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    vendor: Mapped[str | None] = mapped_column(String(128), nullable=True)

    status: Mapped[DeviceStatus] = mapped_column(
        Enum(DeviceStatus), default=DeviceStatus.UNKNOWN
    )
    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    packet_loss_pct: Mapped[float | None] = mapped_column(Float, nullable=True)

    first_seen: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: utcnow()
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: utcnow()
    )

    is_blocked: Mapped[bool] = mapped_column(default=False)
    is_simulated: Mapped[bool] = mapped_column(
        default=False, doc="True if this device only exists because of demo mode."
    )

    metrics = relationship("NetworkMetric", back_populates="device", cascade="all, delete-orphan")
