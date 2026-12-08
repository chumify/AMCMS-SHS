"""Shared audit, notification, and absence-trigger business rules."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.models.attendance import AttendanceRecord, AttendanceSession
from app.models.user import User, UserRole
from app.models.workflow import (
    AdviserAssignment,
    AuditLog,
    PrincipalEscalation,
    StudentCase,
    Subject,
    UserNotification,
)


def audit(
    db: Session,
    actor_id: uuid.UUID,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | str,
    details: str = "",
) -> None:
    db.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            details=details,
        )
    )


def notify(
    db: Session,
    recipient_id: uuid.UUID | None,
    event_type: str,
    message: str,
    entity_type: str | None = None,
    entity_id: uuid.UUID | str | None = None,
) -> None:
    if recipient_id is None:
        return
    db.add(
        UserNotification(
            user_id=recipient_id,
            event_type=event_type,
            message=message,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
        )
    )


def evaluate_absence(
    db: Session,
    record: AttendanceRecord,
    session: AttendanceSession,
    student: User,
    subject: Subject,
) -> StudentCase | None:
    """Create one per-subject referral at two absences and escalation at three."""
    absence_statuses = {"absent", "excused"}
    if record.status not in absence_statuses or session.subject_id is None or session.class_section_id is None:
        return None

    absence_count = (
        db.query(AttendanceRecord)
        .join(AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id)
        .filter(
            AttendanceRecord.student_id == student.id,
            AttendanceRecord.status.in_(absence_statuses),
            AttendanceSession.subject_id == subject.id,
            AttendanceSession.academic_year == session.academic_year,
        )
        .count()
    )
    if absence_count < 2:
        return None

    student_case = (
        db.query(StudentCase)
        .filter(
            StudentCase.student_id == student.id,
            StudentCase.subject_id == subject.id,
            StudentCase.academic_year == session.academic_year,
        )
        .first()
    )
    if student_case is None:
        adviser_assignment = (
            db.query(AdviserAssignment)
            .filter(AdviserAssignment.class_section_id == session.class_section_id)
            .first()
        )
        student_case = StudentCase(
            student_id=student.id,
            subject_id=subject.id,
            class_section_id=session.class_section_id,
            teacher_id=session.teacher_id,
            adviser_id=adviser_assignment.adviser_id if adviser_assignment else None,
            trigger_record_id=record.id,
            academic_year=session.academic_year,
            absence_count=absence_count,
            status="pending_adviser",
        )
        db.add(student_case)
        db.flush()
        notify(
            db,
            student.id,
            "absence_referral",
            f"You reached 2 absences in {subject.name}. Your case has been sent to the Class Adviser.",
            "case",
            student_case.id,
        )
        notify(
            db,
            session.teacher_id,
            "absence_referral",
            f"{student.first_name} {student.last_name} reached {absence_count} absences in {subject.name}; an adviser referral was created.",
            "case",
            student_case.id,
        )
        if adviser_assignment:
            notify(
                db,
                adviser_assignment.adviser_id,
                "absence_referral",
                f"{student.first_name} {student.last_name} reached {absence_count} absences in {subject.name}; adviser review is required.",
                "case",
                student_case.id,
            )
    else:
        student_case.absence_count = absence_count

    if absence_count >= 3:
        escalation = (
            db.query(PrincipalEscalation)
            .filter(PrincipalEscalation.case_id == student_case.id)
            .first()
        )
        if escalation is None:
            escalation = PrincipalEscalation(
                case_id=student_case.id,
                trigger_record_id=record.id,
                subject_id=subject.id,
                absence_count=absence_count,
            )
            db.add(escalation)
            db.flush()
            notify(
                db,
                student.id,
                "principal_escalation",
                f"You reached {absence_count} absences in {subject.name}. The case has been escalated to the Principal.",
                "escalation",
                escalation.id,
            )
            notify(
                db,
                session.teacher_id,
                "principal_escalation",
                f"{student.first_name} {student.last_name} reached {absence_count} absences in {subject.name}; the case was escalated.",
                "escalation",
                escalation.id,
            )
            for guidance_user in db.query(User).filter(User.role == UserRole.guidance, User.is_active):
                notify(
                    db,
                    guidance_user.id,
                    "principal_escalation",
                    f"{student.first_name} {student.last_name} reached {absence_count} absences in {subject.name}.",
                    "escalation",
                    escalation.id,
                )
        else:
            escalation.absence_count = absence_count

    return student_case
