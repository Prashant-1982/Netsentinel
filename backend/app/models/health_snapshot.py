from datetime import datetime

from app.core.timeutils import utcnow

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class HealthSnapshot(Base):
    """
    A point-in-time record of the network health score. Recorded once per
    monitoring cycle so the dashboard can show a trend ("+4.2% from
    yesterday") and a sparkline, instead of only ever showing the current
    number with no context.
    """

    __tablename__ = "health_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    score: Mapped[int] = mapped_column(Integer)
    label: Mapped[str] = mapped_column(String(32))
    devices_online: Mapped[int] = mapped_column(Integer)
    devices_offline: Mapped[int] = mapped_column(Integer)
    active_incidents: Mapped[int] = mapped_column(Integer)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: utcnow(), index=True
    )
