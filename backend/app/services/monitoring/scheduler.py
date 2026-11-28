"""
Background monitoring scheduler.

Runs the same discovery/ping logic used by the manual "Discover Devices"
button, but automatically on a timer, in a dedicated background thread so
it never blocks FastAPI's event loop or request handling. Each cycle opens
its own short-lived DB session (matching the pattern used everywhere else
in this codebase) rather than sharing one across the whole app lifetime.

The interval is configurable via MONITOR_INTERVAL_SECONDS in .env.
"""
import logging
import threading
import time
from datetime import datetime

from app.core.config import get_settings
from app.core.timeutils import utcnow
from app.database.session import SessionLocal
from app.models.device import Device
from app.models.health_snapshot import HealthSnapshot
from app.models.incident import Incident
from app.services.discovery.service import run_discovery
from app.services.health.scoring import calculate_health, get_open_incidents
from app.services.incidents.detector import run_incident_detection
from app.services.settings.runtime import get_effective_settings

logger = logging.getLogger("netsentinel.monitoring")


class MonitoringScheduler:
    def __init__(self) -> None:
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self.last_run_at: datetime | None = None
        self.last_run_summary: dict | None = None
        self.last_error: str | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return  # already running
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="netsentinel-monitor")
        self._thread.start()
        logger.info("Monitoring scheduler started")

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Monitoring scheduler stopped")

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            self._run_once()
            # Re-read the interval fresh each cycle (via a short-lived session) so a
            # change made in the Settings page takes effect on the very next loop,
            # without needing a backend restart.
            db = SessionLocal()
            try:
                interval = max(5, get_effective_settings(db).monitor_interval_seconds)
            except Exception:  # noqa: BLE001 - never let a settings read crash the loop
                interval = max(5, get_settings().MONITOR_INTERVAL_SECONDS)
            finally:
                db.close()

            waited = 0.0
            while waited < interval and not self._stop_event.is_set():
                time.sleep(1)
                waited += 1

    def _run_once(self) -> None:
        db = SessionLocal()
        try:
            summary = run_discovery(db)
            self.last_run_at = utcnow()
            self.last_run_summary = {
                "network_scanned": summary.network_scanned,
                "hosts_checked": summary.hosts_checked,
                "devices_online": summary.devices_online,
                "new_devices": summary.new_devices,
            }
            self.last_error = None
            run_incident_detection(db)
            self._record_health_snapshot(db)
        except Exception as exc:  # noqa: BLE001 - a monitoring cycle failing must never crash the app
            self.last_error = str(exc)
            logger.exception("Monitoring cycle failed")
        finally:
            db.close()

    def _record_health_snapshot(self, db) -> None:
        """
        Captures the current health score after each monitoring cycle so
        the dashboard can show a real trend line instead of just a single
        number with no history.
        """
        devices = db.query(Device).all()
        open_incidents = get_open_incidents(db.query(Incident).all())
        breakdown = calculate_health(devices, open_incidents)

        db.add(
            HealthSnapshot(
                score=breakdown.total_score,
                label=breakdown.label,
                devices_online=sum(1 for d in devices if d.status.value == "online"),
                devices_offline=sum(1 for d in devices if d.status.value == "offline"),
                active_incidents=len(open_incidents),
            )
        )
        db.commit()


# Single shared instance used by the whole app.
scheduler = MonitoringScheduler()
