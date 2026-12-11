"""Administrative access to append-only workflow audit events."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import require_role
from app.models.user import User
from app.models.workflow import AuditLog

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@router.get("/")
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(AuditLog, User)
        .join(User, User.id == AuditLog.actor_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": str(item.id),
            "actor_id": str(actor.id),
            "actor_name": (
                f"{actor.honorific + ' ' if actor.honorific else ''}"
                f"{actor.first_name} {actor.last_name}"
            ),
            "actor_role": actor.role.value,
            "action": item.action,
            "entity_type": item.entity_type,
            "entity_id": item.entity_id,
            "details": item.details,
            "created_at": item.created_at.isoformat(),
        }
        for item, actor in rows
    ]
