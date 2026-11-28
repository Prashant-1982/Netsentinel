from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.device import Device
from app.models.user import User
from app.services.demo.scenarios import SCENARIOS, ensure_demo_devices, run_scenario

router = APIRouter(prefix="/api/demo", tags=["demo"])


class ScenarioRequest(BaseModel):
    scenario: str


@router.get("/status")
def demo_status(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    demo_devices = db.query(Device).filter(Device.is_simulated == True).all()  # noqa: E712
    return {
        "demo_devices_exist": len(demo_devices) > 0,
        "demo_device_count": len(demo_devices),
        "available_scenarios": sorted(SCENARIOS),
    }


@router.post("/scenario")
def trigger_scenario(
    payload: ScenarioRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.scenario not in SCENARIOS:
        raise HTTPException(status_code=400, detail=f"Unknown scenario. Use one of {sorted(SCENARIOS)}")

    ensure_demo_devices(db)
    result = run_scenario(db, payload.scenario)
    return {
        "scenario": result.scenario,
        "devices_affected": result.devices_affected,
        "incidents_created": result.incidents_created,
        "incidents_resolved": result.incidents_resolved,
        "health_score": result.health_score,
    }
