"""Principal review of third-absence escalations."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import require_role
from app.models.attendance import AttendanceRecord, AttendanceSession
from app.models.user import User
from app.models.workflow import (
    AdviserAssignment,
    PrincipalDecision,
    PrincipalEscalation,
    StudentCase,
    Subject,
)
from app.services.workflow import audit, notify

router = APIRouter(prefix="/escalations", tags=["Principal Escalations"])


class PrincipalDecisionRequest(BaseModel):
    decision: str = Field(min_length=2, max_length=100)
    remarks: str = Field(min_length=3, max_length=4000)


@router.get("/")
def list_escalations(
    current_user: dict = Depends(require_role("principal", "guidance", "adviser")),
    db: Session = Depends(get_db),
):
    query = db.query(PrincipalEscalation, StudentCase, User, Subject).join(
        StudentCase, StudentCase.id == PrincipalEscalation.case_id
    ).join(User, User.id == StudentCase.student_id).join(
        Subject, Subject.id == PrincipalEscalation.subject_id
    )
    role = current_user.get("role")
    actor_id = uuid.UUID(str(current_user["sub"]))
    if role == "guidance":
        query = query.filter(StudentCase.guidance_id == actor_id)
    elif role == "adviser":
        query = query.join(
            AdviserAssignment,
            AdviserAssignment.class_section_id == StudentCase.class_section_id,
        ).filter(AdviserAssignment.adviser_id == actor_id)
    rows = query.order_by(PrincipalEscalation.created_at.desc()).limit(500).all()
    result = []
    for escalation, student_case, student, subject in rows:
        trigger = db.query(AttendanceRecord, AttendanceSession).join(
            AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id
        ).filter(AttendanceRecord.id == escalation.trigger_record_id).first()
        decisions = db.query(PrincipalDecision).filter(
            PrincipalDecision.escalation_id == escalation.id
        ).order_by(PrincipalDecision.created_at.asc()).all()
        result.append(
            {
                "id": str(escalation.id),
                "case_id": str(student_case.id),
                "student_id": str(student.id),
                "student_name": f"{student.first_name} {student.last_name}",
                "subject": subject.name,
                "absence_count": escalation.absence_count,
                "trigger_record_id": str(escalation.trigger_record_id),
                "triggered_at": escalation.created_at.isoformat(),
                "trigger_session_id": str(trigger[1].id) if trigger else None,
                "previous_intervention_level": student_case.intervention_level,
                "case_status": student_case.status,
                "status": escalation.status,
                "decisions": [
                    {
                        "decision": item.decision,
                        "remarks": item.remarks,
                        "principal_id": str(item.principal_id),
                        "created_at": item.created_at.isoformat(),
                    }
                    for item in decisions
                ],
            }
        )
    return result


@router.post("/{escalation_id}/decision")
def record_principal_decision(
    escalation_id: uuid.UUID,
    data: PrincipalDecisionRequest,
    current_user: dict = Depends(require_role("principal")),
    db: Session = Depends(get_db),
):
    escalation = db.query(PrincipalEscalation).filter(
        PrincipalEscalation.id == escalation_id
    ).first()
    if escalation is None:
        raise HTTPException(status_code=404, detail="Principal escalation not found.")
    decision = PrincipalDecision(
        escalation_id=escalation.id,
        principal_id=uuid.UUID(str(current_user["sub"])),
        decision=data.decision,
        remarks=data.remarks,
    )
    escalation.status = "reviewed"
    escalation.decision = data.decision
    escalation.decided_by = uuid.UUID(str(current_user["sub"]))
    db.add(decision)
    student_case = db.query(StudentCase).filter(StudentCase.id == escalation.case_id).first()
    audit(
        db, uuid.UUID(str(current_user["sub"])), "principal_decision_recorded",
        "principal_escalation", escalation.id,
        f"decision={data.decision}; remarks={data.remarks}",
    )
    if student_case:
        notify(
            db, student_case.teacher_id, "principal_decision",
            f"The Principal recorded a decision for attendance case {student_case.id}.",
            "escalation", escalation.id,
        )
        notify(
            db, student_case.adviser_id, "principal_decision",
            f"The Principal recorded a decision for attendance case {student_case.id}.",
            "escalation", escalation.id,
        )
        notify(
            db, student_case.guidance_id, "principal_decision",
            f"The Principal recorded a decision for attendance case {student_case.id}.",
            "escalation", escalation.id,
        )
    db.commit()
    db.refresh(decision)
    return {
        "id": str(decision.id),
        "escalation_id": str(escalation.id),
        "decision": decision.decision,
        "remarks": decision.remarks,
        "created_at": decision.created_at.isoformat(),
    }
