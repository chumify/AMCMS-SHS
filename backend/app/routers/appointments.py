"""Case-linked student follow-up appointment scheduling."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user, require_role
from app.models.workflow import AdviserAssignment, Appointment, StudentCase
from app.services.workflow import audit, notify

router = APIRouter(prefix="/appointments", tags=["Appointments"])


class AppointmentCreate(BaseModel):
    case_id: uuid.UUID
    scheduled_at: datetime
    purpose: str = Field(min_length=3, max_length=2000)


class AppointmentUpdate(BaseModel):
    scheduled_at: datetime | None = None
    purpose: str | None = Field(default=None, min_length=3, max_length=2000)
    status: str | None = Field(default=None, pattern="^(scheduled|completed|cancelled)$")


def _appointment_data(item: Appointment) -> dict:
    return {
        "id": str(item.id),
        "case_id": str(item.case_id),
        "student_id": str(item.student_id),
        "staff_id": str(item.staff_id),
        "scheduled_at": item.scheduled_at.isoformat(),
        "purpose": item.purpose,
        "status": item.status,
        "created_at": item.created_at.isoformat(),
    }


@router.post("/")
def create_appointment(
    data: AppointmentCreate,
    current_user: dict = Depends(require_role("guidance")),
    db: Session = Depends(get_db),
):
    student_case = db.query(StudentCase).filter(StudentCase.id == data.case_id).first()
    if student_case is None or student_case.status not in {
        "under_guidance_review", "endorsed"
    }:
        raise HTTPException(status_code=404, detail="A Guidance-managed case is required.")
    if data.scheduled_at.tzinfo is None:
        raise HTTPException(status_code=422, detail="Provide an appointment time with a timezone.")
    appointment = Appointment(
        case_id=student_case.id,
        student_id=student_case.student_id,
        staff_id=uuid.UUID(str(current_user["sub"])),
        scheduled_at=data.scheduled_at,
        purpose=data.purpose,
    )
    db.add(appointment)
    db.flush()
    notify(
        db, student_case.student_id, "appointment_scheduled",
        f"Guidance scheduled a follow-up appointment for {data.scheduled_at.isoformat()}.",
        "appointment", appointment.id,
    )
    audit(
        db, appointment.staff_id, "appointment_scheduled",
        "appointment", appointment.id, data.purpose,
    )
    db.commit()
    db.refresh(appointment)
    return _appointment_data(appointment)


@router.get("/")
def list_appointments(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = current_user.get("role")
    actor_id = uuid.UUID(str(current_user["sub"]))
    query = db.query(Appointment)
    if role == "student":
        query = query.filter(Appointment.student_id == actor_id)
    elif role == "guidance":
        query = query.filter(Appointment.staff_id == actor_id)
    elif role == "adviser":
        query = query.join(StudentCase, StudentCase.id == Appointment.case_id).join(
            AdviserAssignment,
            AdviserAssignment.class_section_id == StudentCase.class_section_id,
        ).filter(AdviserAssignment.adviser_id == actor_id)
    elif role != "principal":
        raise HTTPException(status_code=403, detail="Appointments are outside your authorized scope.")
    rows = query.order_by(Appointment.scheduled_at.desc()).limit(500).all()
    return [_appointment_data(item) for item in rows]


@router.put("/{appointment_id}")
def update_appointment(
    appointment_id: uuid.UUID,
    data: AppointmentUpdate,
    current_user: dict = Depends(require_role("guidance")),
    db: Session = Depends(get_db),
):
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.staff_id == uuid.UUID(str(current_user["sub"])),
    ).first()
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if field == "scheduled_at" and value is not None and value.tzinfo is None:
            raise HTTPException(status_code=422, detail="Provide an appointment time with a timezone.")
        if value is not None:
            setattr(appointment, field, value)
    audit(
        db, uuid.UUID(str(current_user["sub"])), "appointment_updated",
        "appointment", appointment.id, str(changes),
    )
    db.commit()
    db.refresh(appointment)
    return _appointment_data(appointment)


@router.delete("/{appointment_id}")
def cancel_appointment(
    appointment_id: uuid.UUID,
    current_user: dict = Depends(require_role("guidance")),
    db: Session = Depends(get_db),
):
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.staff_id == uuid.UUID(str(current_user["sub"])),
    ).first()
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    appointment.status = "cancelled"
    audit(
        db, uuid.UUID(str(current_user["sub"])), "appointment_cancelled",
        "appointment", appointment.id,
    )
    db.commit()
    return {"id": str(appointment.id), "status": appointment.status}
