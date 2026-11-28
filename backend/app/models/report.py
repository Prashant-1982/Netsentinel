from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.timeutils import utcnow
from app.database.session import Base


class Report(Base):
    """
    A generated network report snapshot. Stored so past reports can be
    viewed again later without recomputing them from raw metrics history.
    """

    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    period_label: Mapped[str] = mapped_column(String(16))  # "24h" | "7d" | "30d"
    period_start: Mapped[datetime] = mapped_column(DateTime)
    period_end: Mapped[datetime] = mapped_column(DateTime)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    generated_by: Mapped[str] = mapped_column(String(64))

    total_devices: Mapped[int] = mapped_column(Integer)
    avg_devices_online: Mapped[float] = mapped_column(Float)
    avg_devices_offline: Mapped[float] = mapped_column(Float)
    avg_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_packet_loss_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    health_score: Mapped[int] = mapped_column(Integer)

    incidents_total: Mapped[int] = mapped_column(Integer)
    incidents_critical: Mapped[int] = mapped_column(Integer)
    incidents_high: Mapped[int] = mapped_column(Integer)

    most_affected_devices_json: Mapped[str] = mapped_column(Text)  # JSON list, kept simple for the MVP
    recommendations_json: Mapped[str] = mapped_column(Text)  # JSON list of strings
