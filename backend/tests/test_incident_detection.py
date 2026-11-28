"""
Tests for the incident detection engine, using a throwaway in-memory
SQLite database so they don't touch netsentinel.db.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.session import Base
from app.models.device import Device, DeviceStatus
from app.models.incident import Incident, IncidentStatus, IncidentType
from app.services.incidents.detector import run_incident_detection


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


def test_offline_device_creates_incident(db_session):
    device = Device(name="pc-1", ip_address="192.168.1.10", status=DeviceStatus.OFFLINE)
    db_session.add(device)
    db_session.commit()

    result = run_incident_detection(db_session)
    assert result["created"] == 1

    incident = db_session.query(Incident).first()
    assert incident.incident_type == IncidentType.DEVICE_OFFLINE
    assert incident.status == IncidentStatus.OPEN
    assert str(device.id) in incident.affected_device_ids.split(",")


def test_multiple_devices_same_subnet_creates_segment_incident(db_session):
    for i in range(3):
        db_session.add(
            Device(name=f"pc-{i}", ip_address=f"192.168.1.{10+i}", status=DeviceStatus.OFFLINE)
        )
    db_session.commit()

    result = run_incident_detection(db_session)
    assert result["created"] == 1  # one segment incident, not 3 individual ones

    incident = db_session.query(Incident).first()
    assert incident.incident_type == IncidentType.SEGMENT_FAILURE
    assert len(incident.affected_device_ids.split(",")) == 3


def test_healthy_device_creates_no_incident(db_session):
    db_session.add(
        Device(name="pc-1", ip_address="192.168.1.10", status=DeviceStatus.ONLINE, latency_ms=10, packet_loss_pct=0)
    )
    db_session.commit()

    result = run_incident_detection(db_session)
    assert result["created"] == 0


def test_recovered_device_auto_resolves_incident(db_session):
    device = Device(name="pc-1", ip_address="192.168.1.10", status=DeviceStatus.OFFLINE)
    db_session.add(device)
    db_session.commit()

    run_incident_detection(db_session)
    assert db_session.query(Incident).filter(Incident.status == IncidentStatus.OPEN).count() == 1

    device.status = DeviceStatus.ONLINE
    device.latency_ms = 5
    device.packet_loss_pct = 0
    db_session.commit()

    result = run_incident_detection(db_session)
    assert result["resolved"] == 1
    incident = db_session.query(Incident).first()
    assert incident.status == IncidentStatus.RESOLVED
    assert incident.resolved_at is not None


def test_duplicate_cycles_do_not_spam_incidents(db_session):
    db_session.add(Device(name="pc-1", ip_address="192.168.1.10", status=DeviceStatus.OFFLINE))
    db_session.commit()

    run_incident_detection(db_session)
    run_incident_detection(db_session)
    run_incident_detection(db_session)

    assert db_session.query(Incident).count() == 1
