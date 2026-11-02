"""Persisted, per-account workflow notifications."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.workflow import UserNotification

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/")
def list_notifications(
    unread_only: bool = False,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(UserNotification).filter(
        UserNotification.user_id == uuid.UUID(str(current_user["sub"]))
    )
    if unread_only:
        query = query.filter(UserNotification.read_at.is_(None))
    rows = query.order_by(UserNotification.created_at.desc()).limit(200).all()
    return [
        {
            "id": str(item.id),
            "event_type": item.event_type,
            "message": item.message,
            "entity_type": item.entity_type,
            "entity_id": item.entity_id,
            "read_at": item.read_at.isoformat() if item.read_at else None,
            "created_at": item.created_at.isoformat(),
        }
        for item in rows
    ]


@router.put("/{notification_id}/read")
def mark_as_read(
    notification_id: uuid.UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notification = db.query(UserNotification).filter(
        UserNotification.id == notification_id,
        UserNotification.user_id == uuid.UUID(str(current_user["sub"])),
    ).first()
    if notification is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    if notification.read_at is None:
        notification.read_at = datetime.now(timezone.utc)
        db.commit()
    return {"id": str(notification.id), "read_at": notification.read_at.isoformat()}


@router.put("/read-all")
def mark_all_as_read(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    count = (
        db.query(UserNotification)
        .filter(
            UserNotification.user_id == uuid.UUID(str(current_user["sub"])),
            UserNotification.read_at.is_(None),
        )
        .update({"read_at": now}, synchronize_session=False)
    )
    db.commit()
    return {"updated_count": count}
