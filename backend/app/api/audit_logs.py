from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.audit_log import AuditLogRead

router = APIRouter(prefix="/api/audit-logs", tags=["audit-logs"])


@router.get("", response_model=list[AuditLogRead])
def list_audit_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    action: str | None = None,
    actor: str | None = None,
    limit: int = Query(default=100, le=500),
):
    """
    Every management action (block/unblock/disconnect a device, acknowledge/
    resolve an incident) writes one of these - see _record_audit() in
    devices.py and the equivalent in incidents.py. This is a read-only view
    over that immutable log.
    """
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)
    if actor:
        query = query.filter(AuditLog.actor == actor)
    logs = query.order_by(AuditLog.created_at.desc()).limit(limit).all()
    return logs
