import enum
from datetime import datetime

from app.core.timeutils import utcnow

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class IncidentSeverity(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(str, enum.Enum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class IncidentType(str, enum.Enum):
    DEVICE_OFFLINE = "device_offline"
    HIGH_LATENCY = "high_latency"
    PACKET_LOSS = "packet_loss"
    SEGMENT_FAILURE = "segment_failure"


class Incident(Base):
    """
    An automatically detected network incident.

    `possible_cause` is always phrased as an inference (see rule-based
    root-cause engine), never presented as a confirmed fact.
    """

    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_type: Mapped[IncidentType] = mapped_column(Enum(IncidentType))
    severity: Mapped[IncidentSeverity] = mapped_column(Enum(IncidentSeverity))
    status: Mapped[IncidentStatus] = mapped_column(Enum(IncidentStatus), default=IncidentStatus.OPEN)

    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)

    # Comma-separated device IDs affected. Kept simple for the hackathon MVP;
    # a proper many-to-many join table is a natural follow-up (see README).
    affected_device_ids: Mapped[str] = mapped_column(String(512), default="")

    observed_evidence: Mapped[str] = mapped_column(Text, doc="Raw metrics that triggered this incident.")
    possible_cause: Mapped[str] = mapped_column(Text, doc="Rule-engine inference, phrased as a hypothesis.")
    recommended_action: Mapped[str] = mapped_column(Text)

    is_simulated: Mapped[bool] = mapped_column(default=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: utcnow(), index=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    events = relationship("IncidentEvent", back_populates="incident", cascade="all, delete-orphan")


class IncidentEvent(Base):
    """A timeline entry attached to an incident (created, acknowledged, resolved, note, etc.)."""

    __tablename__ = "incident_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"), index=True)
    event_type: Mapped[str] = mapped_column(String(64))
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: utcnow()
    )

    incident = relationship("Incident", back_populates="events")
