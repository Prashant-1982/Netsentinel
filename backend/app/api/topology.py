from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.services.topology.service import build_demo_topology, build_topology

router = APIRouter(prefix="/api/topology", tags=["topology"])


@router.get("")
def get_topology(
    demo: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = build_demo_topology() if demo else build_topology(db)
    return {
        "nodes": [n.__dict__ for n in result.nodes],
        "edges": [e.__dict__ for e in result.edges],
        "gateway_detected": result.gateway_detected,
        "gateway_ip": result.gateway_ip,
        "is_demo": result.is_demo,
        "note": result.note,
    }
