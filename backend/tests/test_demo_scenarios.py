import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.session import Base
from app.models.device import DeviceStatus
from app.models.incident import Incident, IncidentStatus, IncidentType
from app.services.demo.scenarios import DEMO_DEVICE_SEEDS, ensure_demo_devices, run_scenario


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


def test_ensure_demo_devices_is_idempotent(db_session):
    first = ensure_demo_devices(db_session)
    second = ensure_demo_devices(db_session)
    assert len(first) == len(DEMO_DEVICE_SEEDS)
    assert [d.id for d in first] == [d.id for d in second]  # same rows, not duplicated


def test_all_demo_devices_are_flagged_simulated(db_session):
    devices = ensure_demo_devices(db_session)
    assert all(d.is_simulated for d in devices)


def test_device_offline_scenario_creates_incident(db_session):
    result = run_scenario(db_session, "device_offline")
    assert result.incidents_created == 1
    incident = db_session.query(Incident).first()
    assert incident.incident_type == IncidentType.DEVICE_OFFLINE
    assert incident.is_simulated is True


def test_segment_failure_scenario_creates_one_grouped_incident(db_session):
    result = run_scenario(db_session, "segment_failure")
    assert result.incidents_created == 1
    incident = db_session.query(Incident).first()
    assert incident.incident_type == IncidentType.SEGMENT_FAILURE
    assert len(incident.affected_device_ids.split(",")) == 3


def test_normal_scenario_resolves_prior_incidents(db_session):
    run_scenario(db_session, "device_offline")
    assert db_session.query(Incident).filter(Incident.status == IncidentStatus.OPEN).count() == 1

    result = run_scenario(db_session, "normal")
    assert result.incidents_resolved >= 1
    assert db_session.query(Incident).filter(Incident.status == IncidentStatus.OPEN).count() == 0


def test_scenario_devices_all_online_after_normal(db_session):
    run_scenario(db_session, "segment_failure")
    run_scenario(db_session, "normal")
    devices = ensure_demo_devices(db_session)
    assert all(d.status == DeviceStatus.ONLINE for d in devices)
