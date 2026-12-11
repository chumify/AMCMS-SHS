"""Attendance sessions and short-lived student QR credentials."""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.middleware.auth import get_current_user, require_role
from app.models.attendance import (
    AttendanceCorrection,
    AttendanceRecord,
    AttendanceSession,
    StudentQrToken,
)
from app.models.user import Student, User
from app.models.workflow import (
    AdviserAssignment,
    ClassSection,
    StudentEnrollment,
    Subject,
    TeacherAssignment,
)
from app.services.workflow import audit, evaluate_absence, notify
from app.utils.qr import generate_qr_code, generate_session_token

router = APIRouter(prefix="/attendance", tags=["Attendance"])
QR_LIFETIME = timedelta(minutes=settings.QR_CODE_EXPIRY_MINUTES)


class CreateSessionRequest(BaseModel):
    class_name: str = Field(min_length=1, max_length=100)
    subject_name: str = Field(min_length=1, max_length=150)
    academic_year: str = Field(default="2026-2027", min_length=4, max_length=20)
    grading_period: str = Field(default="1st Semester", min_length=1, max_length=40)
    scheduled_start_at: datetime | None = None
    scheduled_end_at: datetime | None = None


class ScanRequest(BaseModel):
    session_id: uuid.UUID
    qr_token: str = Field(min_length=1, max_length=256)


def _session_response(session: AttendanceSession, db: Session) -> dict:
    records = (
        db.query(AttendanceRecord, User, Student)
        .join(User, User.id == AttendanceRecord.student_id)
        .outerjoin(Student, Student.user_id == User.id)
        .filter(AttendanceRecord.session_id == session.id)
        .order_by(AttendanceRecord.timestamp.desc())
        .all()
    )
    return {
        "id": str(session.id),
        "class_name": session.class_name,
        "subject_name": session.subject_name,
        "status": session.status,
        "created_at": session.created_at.isoformat(),
        "academic_year": session.academic_year,
        "grading_period": session.grading_period,
        "attendees": [
            {
                "id": str(record.id),
                "student_id": str(user.id),
                "student_number": student.student_id_number if student else user.account_id,
                "name": f"{user.honorific + ' ' if user.honorific else ''}{user.first_name} {user.last_name}",
                "year_level": student.grade_level if student else None,
                "section": student.section if student else None,
                "time": record.timestamp.isoformat(),
                "status": record.status,
            }
            for record, user, student in records
        ],
    }


def _parse_qr_token(value: str) -> str:
    token = value.strip()
    if token.startswith("AMCMS:"):
        token = token.removeprefix("AMCMS:")
    return token


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


@router.post("/student-qr")
def issue_student_qr(
    current_user: dict = Depends(require_role("student")),
    db: Session = Depends(get_db),
):
    """Issue one active, single-use student QR credential."""
    student_id = uuid.UUID(str(current_user["sub"]))
    student_profile = db.query(User).filter(
        User.id == student_id,
        User.role == "student",
        User.is_active.is_(True),
    ).first()
    if student_profile is None:
        raise HTTPException(status_code=403, detail="A valid active student account is required.")

    now = datetime.now(timezone.utc)
    active_qrs = db.query(StudentQrToken).filter(
        StudentQrToken.student_id == student_id,
        StudentQrToken.used_at.is_(None),
    ).all()
    for active_qr in active_qrs:
        active_qr.used_at = now

    raw_token = generate_session_token()
    expires_at = now + QR_LIFETIME
    db.add(
        StudentQrToken(
            student_id=student_id,
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            expires_at=expires_at,
        )
    )
    db.commit()
    return {
        "qr_code": generate_qr_code(f"AMCMS:{raw_token}"),
        "expires_at": expires_at.isoformat(),
        "expires_in_seconds": int(QR_LIFETIME.total_seconds()),
    }


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
def create_session(
    data: CreateSessionRequest,
    current_user: dict = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    """Start an attendance session for a teacher's class."""
    teacher_id = uuid.UUID(str(current_user["sub"]))
    class_section = (
        db.query(ClassSection)
        .filter(ClassSection.name == data.class_name.strip())
        .first()
    )
    subject = db.query(Subject).filter(Subject.name == data.subject_name.strip()).first()
    if class_section is None or subject is None:
        raise HTTPException(
            status_code=404,
            detail="Select a class and subject assigned to your account.",
        )
    assignment = (
        db.query(TeacherAssignment)
        .filter(
            TeacherAssignment.teacher_id == teacher_id,
            TeacherAssignment.class_section_id == class_section.id,
            TeacherAssignment.subject_id == subject.id,
            TeacherAssignment.academic_year == data.academic_year,
            TeacherAssignment.grading_period == data.grading_period,
        )
        .first()
    )
    if assignment is None:
        raise HTTPException(
            status_code=403,
            detail="You are not assigned to teach this subject for the selected class and period.",
        )
    now = datetime.now(timezone.utc)
    active_sessions = (
        db.query(AttendanceSession)
        .filter(
            AttendanceSession.teacher_id == teacher_id,
            AttendanceSession.status == "active",
        )
        .all()
    )
    for active_session in active_sessions:
        _finalize_session(db, active_session, now)
    session = AttendanceSession(
        teacher_id=teacher_id,
        class_section_id=class_section.id,
        subject_id=subject.id,
        class_name=class_section.name,
        subject_name=subject.name,
        academic_year=data.academic_year,
        grading_period=data.grading_period,
        scheduled_start_at=data.scheduled_start_at,
        scheduled_end_at=data.scheduled_end_at,
        status="active",
    )
    db.add(session)
    db.flush()
    audit(db, teacher_id, "attendance_session_started", "attendance_session", session.id)
    db.commit()
    db.refresh(session)
    return _session_response(session, db)


@router.get("/sessions")
def list_sessions(
    current_user: dict = Depends(
        require_role("teacher", "adviser", "registrar", "principal", "admin")
    ),
    db: Session = Depends(get_db),
):
    _finalize_expired_sessions(db, datetime.now(timezone.utc))
    query = db.query(AttendanceSession)
    if current_user.get("role") == "teacher":
        query = query.filter(AttendanceSession.teacher_id == uuid.UUID(str(current_user["sub"])))
    sessions = query.order_by(AttendanceSession.created_at.desc()).limit(50).all()
    return [_session_response(session, db) for session in sessions]


@router.get("/sessions/{session_id}")
def get_session(
    session_id: uuid.UUID,
    current_user: dict = Depends(
        require_role("teacher", "adviser", "registrar", "principal", "admin")
    ),
    db: Session = Depends(get_db),
):
    session = db.query(AttendanceSession).filter(AttendanceSession.id == session_id).first()
    if session is None:
        raise HTTPException(status_code=404, detail="Attendance session not found.")
    if current_user.get("role") == "teacher" and str(session.teacher_id) != current_user.get("sub"):
        raise HTTPException(status_code=403, detail="You cannot access another teacher's session.")
    if current_user.get("role") == "adviser":
        assignment = db.query(AdviserAssignment).filter(
            AdviserAssignment.adviser_id == uuid.UUID(str(current_user["sub"])),
            AdviserAssignment.class_section_id == session.class_section_id,
        ).first()
        if assignment is None:
            raise HTTPException(status_code=403, detail="This session is outside your assigned class.")
    return _session_response(session, db)


@router.post("/sessions/{session_id}/close")
def close_session(
    session_id: uuid.UUID,
    current_user: dict = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    session = db.query(AttendanceSession).filter(AttendanceSession.id == session_id).first()
    if session is None or str(session.teacher_id) != current_user.get("sub"):
        raise HTTPException(status_code=404, detail="Attendance session not found.")
    if session.status == "active":
        _finalize_session(db, session, datetime.now(timezone.utc))
        audit(
            db,
            uuid.UUID(str(current_user["sub"])),
            "attendance_session_closed",
            "attendance_session",
            session.id,
        )
        db.commit()
    return _session_response(session, db)


@router.post("/scan")
def submit_scan(
    data: ScanRequest,
    current_user: dict = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    """Validate a student's current QR and record the teacher-scanned check-in."""
    _finalize_expired_sessions(db, datetime.now(timezone.utc))
    teacher_id = uuid.UUID(str(current_user["sub"]))
    session = (
        db.query(AttendanceSession)
        .filter(
            AttendanceSession.id == data.session_id,
            AttendanceSession.teacher_id == teacher_id,
            AttendanceSession.status == "active",
        )
        .first()
    )
    if session is None:
        raise HTTPException(status_code=409, detail="Start an active class session before scanning.")

    token = _parse_qr_token(data.qr_token)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    qr_token = (
        db.query(StudentQrToken)
        .filter(StudentQrToken.token_hash == token_hash)
        .with_for_update()
        .first()
    )
    now = datetime.now(timezone.utc)
    if (
        qr_token is None
        or qr_token.used_at is not None
        or _utc(qr_token.expires_at) <= now
    ):
        raise HTTPException(
            status_code=400,
            detail="This student QR is expired or has already been used. Ask the student to renew it.",
        )

    student = db.query(User).filter(User.id == qr_token.student_id, User.role == "student").first()
    if student is None or not student.is_active:
        raise HTTPException(status_code=400, detail="The QR does not belong to an active student.")
    student_profile = db.query(Student).filter(Student.user_id == student.id).first()

    enrollment = (
        db.query(StudentEnrollment)
        .filter(
            StudentEnrollment.student_id == student.id,
            StudentEnrollment.subject_id == session.subject_id,
            StudentEnrollment.class_section_id == session.class_section_id,
            StudentEnrollment.academic_year == session.academic_year,
            StudentEnrollment.grading_period == session.grading_period,
            StudentEnrollment.is_active.is_(True),
        )
        .first()
    )
    if enrollment is None:
        raise HTTPException(
            status_code=403,
            detail="This student is not enrolled in the selected class and subject.",
        )

    existing_record = db.query(AttendanceRecord).filter(
        AttendanceRecord.session_id == session.id,
        AttendanceRecord.student_id == student.id,
    ).first()
    if existing_record is not None:
        raise HTTPException(
            status_code=409,
            detail="This student is already recorded for the active class session.",
        )

    late_reference = (
        _utc(session.scheduled_start_at)
        if session.scheduled_start_at is not None
        else _utc(session.created_at)
    )
    attendance_status = (
        "late"
        if now > late_reference + timedelta(minutes=settings.LATE_THRESHOLD_MINUTES)
        else "present"
    )
    try:
        qr_token.used_at = now
        record = AttendanceRecord(
            session_id=session.id,
            student_id=student.id,
            status=attendance_status,
            excuse_classification="unclassified",
            recording_method="teacher_scan",
        )
        db.add(record)
        db.flush()
        notify(
            db,
            student.id,
            "attendance_recorded",
            f"Your {session.subject_name} attendance was recorded as {attendance_status}.",
            "attendance_record",
            record.id,
        )
        audit(
            db,
            teacher_id,
            "attendance_recorded",
            "attendance_record",
            record.id,
            f"student={student.id}; subject={session.subject_name}; status={attendance_status}",
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This student is already recorded for the active class session.",
        ) from exc

    db.refresh(record)
    return {
        "id": str(record.id),
        "student_id": str(student.id),
        "student_number": student_profile.student_id_number if student_profile else student.account_id,
        "name": f"{student.first_name} {student.last_name}",
        "year_level": student_profile.grade_level if student_profile else None,
        "section": student_profile.section if student_profile else None,
        "subject_name": session.subject_name,
        "class_name": session.class_name,
        "teacher_id": str(session.teacher_id),
        "time": record.timestamp.isoformat(),
        "status": record.status,
    }


def _finalize_session(db: Session, session: AttendanceSession, closed_at: datetime) -> None:
    if session.status != "active":
        return
    session.status = "closed"
    session.ended_at = closed_at
    if session.class_section_id is None or session.subject_id is None:
        return
    enrollments = (
        db.query(StudentEnrollment, User)
        .join(User, User.id == StudentEnrollment.student_id)
        .filter(
            StudentEnrollment.class_section_id == session.class_section_id,
            StudentEnrollment.subject_id == session.subject_id,
            StudentEnrollment.academic_year == session.academic_year,
            StudentEnrollment.grading_period == session.grading_period,
            StudentEnrollment.is_active.is_(True),
            User.is_active.is_(True),
        )
        .all()
    )
    subject = db.query(Subject).filter(Subject.id == session.subject_id).first()
    if subject is None:
        raise HTTPException(status_code=409, detail="The session subject is no longer available.")
    for _, student in enrollments:
        existing = (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.session_id == session.id,
                AttendanceRecord.student_id == student.id,
            )
            .first()
        )
        if existing:
            continue
        absent_record = AttendanceRecord(
            session_id=session.id,
            student_id=student.id,
            status="absent",
            excuse_classification="unclassified",
            recording_method="session_finalization",
            timestamp=closed_at,
        )
        db.add(absent_record)
        db.flush()
        notify(
            db,
            student.id,
            "attendance_marked_absent",
            f"You were marked absent in {session.class_name} - {subject.name}.",
            "attendance_record",
            absent_record.id,
        )
        notify(
            db,
            session.teacher_id,
            "attendance_marked_absent",
            f"{student.first_name} {student.last_name} was marked absent in {subject.name}.",
            "attendance_record",
            absent_record.id,
        )
        evaluate_absence(db, absent_record, session, student, subject)


def _finalize_expired_sessions(db: Session, now: datetime) -> None:
    expired_sessions = (
        db.query(AttendanceSession)
        .filter(
            AttendanceSession.status == "active",
            AttendanceSession.scheduled_end_at.is_not(None),
        )
        .all()
    )
    changed = False
    for session in expired_sessions:
        if session.scheduled_end_at is not None and _utc(session.scheduled_end_at) <= now:
            _finalize_session(db, session, now)
            changed = True
    if changed:
        db.commit()


@router.get("/records")
def get_records(
    current_user: dict = Depends(
        require_role("teacher", "adviser", "registrar", "principal", "admin", "student")
    ),
    db: Session = Depends(get_db),
):
    query = db.query(AttendanceRecord, AttendanceSession, User, Student).join(
        AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id
    ).join(User, User.id == AttendanceRecord.student_id)
    query = query.outerjoin(Student, Student.user_id == User.id)
    if current_user.get("role") == "teacher":
        query = query.filter(
            AttendanceSession.teacher_id == uuid.UUID(str(current_user["sub"]))
        )
    elif current_user.get("role") == "adviser":
        query = query.join(
            AdviserAssignment,
            AdviserAssignment.class_section_id == AttendanceSession.class_section_id,
        ).filter(AdviserAssignment.adviser_id == uuid.UUID(str(current_user["sub"])))
    elif current_user.get("role") == "student":
        query = query.filter(
            AttendanceRecord.student_id == uuid.UUID(str(current_user["sub"]))
        )
    rows = query.order_by(AttendanceRecord.timestamp.desc()).limit(500).all()
    return [
        {
            "id": str(record.id),
            "session_id": str(session.id),
            "student_id": str(student.id),
            "student_number": student_profile.student_id_number if student_profile else student.account_id,
            "student_name": f"{student.honorific + ' ' if student.honorific else ''}{student.first_name} {student.last_name}",
            "year_level": student_profile.grade_level if student_profile else None,
            "section": student_profile.section if student_profile else None,
            "class_name": session.class_name,
            "subject_name": session.subject_name,
            "timestamp": record.timestamp.isoformat(),
            "status": record.status,
            "excuse_classification": record.excuse_classification,
            "recording_method": record.recording_method,
            "teacher_id": str(session.teacher_id),
        }
        for record, session, student, student_profile in rows
    ]


@router.get("/students/{student_id}/summary")
def student_summary(
    student_id: str,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return recorded attendance totals while restricting student self-service."""
    if current_user.get("role") == "student" and current_user.get("sub") != student_id:
        raise HTTPException(
            status_code=403,
            detail="Students can only access their own attendance summary.",
        )
    if current_user.get("role") not in {
        "student", "teacher", "adviser", "guidance", "registrar", "principal", "admin"
    }:
        raise HTTPException(status_code=403, detail="Attendance summary is outside your authorized scope.")
    try:
        student_uuid = uuid.UUID(student_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Student not found.") from exc

    role = current_user.get("role")
    actor_id = uuid.UUID(str(current_user["sub"]))
    if role == "teacher" and not db.query(TeacherAssignment).join(
        StudentEnrollment,
        (StudentEnrollment.class_section_id == TeacherAssignment.class_section_id)
        & (StudentEnrollment.subject_id == TeacherAssignment.subject_id)
        & (StudentEnrollment.academic_year == TeacherAssignment.academic_year)
        & (StudentEnrollment.grading_period == TeacherAssignment.grading_period),
    ).filter(
        TeacherAssignment.teacher_id == actor_id,
        StudentEnrollment.student_id == student_uuid,
        StudentEnrollment.is_active.is_(True),
    ).first():
        raise HTTPException(status_code=403, detail="Student is outside your teaching assignment.")
    if role == "adviser" and not db.query(Student).join(
        StudentEnrollment, StudentEnrollment.student_id == Student.user_id
    ).join(
        AdviserAssignment,
        AdviserAssignment.class_section_id == StudentEnrollment.class_section_id,
    ).filter(
        AdviserAssignment.adviser_id == actor_id,
        Student.user_id == student_uuid,
        StudentEnrollment.is_active.is_(True),
    ).first():
        raise HTTPException(status_code=403, detail="Student is outside your adviser assignment.")

    totals_query = (
        db.query(AttendanceRecord.status, AttendanceSession.subject_name)
        .join(AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id)
        .filter(AttendanceRecord.student_id == student_uuid)
    )
    if role == "teacher":
        totals_query = totals_query.join(
            TeacherAssignment,
            (TeacherAssignment.teacher_id == AttendanceSession.teacher_id)
            & (TeacherAssignment.subject_id == AttendanceSession.subject_id)
            & (TeacherAssignment.class_section_id == AttendanceSession.class_section_id)
            & (TeacherAssignment.academic_year == AttendanceSession.academic_year)
            & (TeacherAssignment.grading_period == AttendanceSession.grading_period),
        ).filter(TeacherAssignment.teacher_id == actor_id)
    elif role == "adviser":
        totals_query = totals_query.join(
            AdviserAssignment,
            AdviserAssignment.class_section_id == AttendanceSession.class_section_id,
        ).filter(AdviserAssignment.adviser_id == actor_id)
    totals = totals_query.all()

    present = sum(1 for attendance_status, _ in totals if attendance_status == "present")
    attended = sum(
        1 for attendance_status, _ in totals if attendance_status in {"present", "late"}
    )
    total = len(totals)
    return {
        "student_id": student_id,
        "total_sessions": total,
        "present": present,
        "late": sum(1 for attendance_status, _ in totals if attendance_status == "late"),
        "absent": sum(1 for attendance_status, _ in totals if attendance_status == "absent"),
        "attendance_rate": round(attended / total * 100, 1) if total else 0.0,
        "by_subject": [
            {
                "subject": subject,
                "present": sum(1 for s, sub in totals if sub == subject and s == "present"),
                "late": sum(1 for s, sub in totals if sub == subject and s == "late"),
                "absent": sum(1 for s, sub in totals if sub == subject and s == "absent"),
            }
            for subject in sorted({subject for _, subject in totals})
        ],
    }


class AttendanceCorrectionRequest(BaseModel):
    status: str = Field(pattern="^(present|late|absent|excused)$")
    reason: str = Field(min_length=8, max_length=1000)


@router.post("/records/{record_id}/corrections")
def correct_attendance_record(
    record_id: uuid.UUID,
    data: AttendanceCorrectionRequest,
    current_user: dict = Depends(require_role("adviser", "registrar", "principal", "admin")),
    db: Session = Depends(get_db),
):
    record = db.query(AttendanceRecord).filter(AttendanceRecord.id == record_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Attendance record not found.")
    session = db.query(AttendanceSession).filter(AttendanceSession.id == record.session_id).first()
    if session is None:
        raise HTTPException(status_code=404, detail="Attendance session not found.")
    if current_user.get("role") == "adviser":
        assigned = db.query(AdviserAssignment).filter(
            AdviserAssignment.adviser_id == uuid.UUID(str(current_user["sub"])),
            AdviserAssignment.class_section_id == session.class_section_id,
        ).first()
        if assigned is None:
            raise HTTPException(status_code=403, detail="This record is outside your assigned class.")

    original_status = record.status
    record.status = data.status
    if data.status in {"absent", "excused"} and session.subject_id is not None:
        student = db.query(User).filter(User.id == record.student_id).first()
        subject = db.query(Subject).filter(Subject.id == session.subject_id).first()
        if student is not None and subject is not None:
            evaluate_absence(db, record, session, student, subject)
    correction = AttendanceCorrection(
        record_id=record.id,
        original_status=original_status,
        corrected_status=data.status,
        reason=data.reason,
        approved_by=uuid.UUID(str(current_user["sub"])),
    )
    db.add(correction)
    audit(
        db,
        uuid.UUID(str(current_user["sub"])),
        "attendance_corrected",
        "attendance_record",
        record.id,
        f"{original_status} -> {data.status}; reason={data.reason}",
    )
    db.commit()
    db.refresh(correction)
    return {
        "record_id": str(record.id),
        "original_status": original_status,
        "corrected_status": record.status,
        "reason": data.reason,
        "approved_by": current_user["sub"],
        "corrected_at": correction.corrected_at.isoformat(),
    }


@router.get("/classes")
def teacher_classes(
    current_user: dict = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    assignments = (
        db.query(TeacherAssignment, ClassSection, Subject)
        .join(ClassSection, ClassSection.id == TeacherAssignment.class_section_id)
        .join(Subject, Subject.id == TeacherAssignment.subject_id)
        .filter(TeacherAssignment.teacher_id == uuid.UUID(str(current_user["sub"])))
        .all()
    )
    return [
        {
            "class_name": section.name,
            "subject_name": subject.name,
            "academic_year": assignment.academic_year,
            "grading_period": assignment.grading_period,
            "total_enrolled": db.query(StudentEnrollment)
            .filter(
                StudentEnrollment.class_section_id == section.id,
                StudentEnrollment.subject_id == subject.id,
                StudentEnrollment.academic_year == assignment.academic_year,
                StudentEnrollment.grading_period == assignment.grading_period,
                StudentEnrollment.is_active.is_(True),
            )
            .count(),
        }
        for assignment, section, subject in assignments
    ]


@router.get("/classes/{class_id}/summary")
def class_summary(
    class_id: str,
    current_user: dict = Depends(
        require_role("teacher", "adviser", "registrar", "principal", "admin")
    ),
    db: Session = Depends(get_db),
):
    """Return the class's recorded attendance and current enrollment size."""
    section = db.query(ClassSection).filter(ClassSection.name == class_id).first()
    if section is None:
        try:
            section = db.query(ClassSection).filter(
                ClassSection.id == uuid.UUID(class_id)
            ).first()
        except ValueError:
            section = None
    if section is None:
        raise HTTPException(status_code=404, detail="Class section not found.")
    actor_id = uuid.UUID(str(current_user["sub"]))
    if current_user.get("role") == "teacher" and not db.query(TeacherAssignment).filter(
        TeacherAssignment.teacher_id == actor_id,
        TeacherAssignment.class_section_id == section.id,
    ).first():
        raise HTTPException(status_code=403, detail="This class is outside your teaching assignment.")
    if current_user.get("role") == "adviser" and not db.query(AdviserAssignment).filter(
        AdviserAssignment.adviser_id == actor_id,
        AdviserAssignment.class_section_id == section.id,
    ).first():
        raise HTTPException(status_code=403, detail="This class is outside your adviser assignment.")
    enrolled = db.query(StudentEnrollment).filter(
        StudentEnrollment.class_section_id == section.id,
        StudentEnrollment.is_active.is_(True),
    ).count()
    sessions = db.query(AttendanceSession).filter(
        AttendanceSession.class_section_id == section.id,
        AttendanceSession.status == "closed",
    ).all()
    total_records = sum(
        db.query(AttendanceRecord).filter(AttendanceRecord.session_id == item.id).count()
        for item in sessions
    )
    attended = sum(
        db.query(AttendanceRecord)
        .filter(
            AttendanceRecord.session_id == item.id,
            AttendanceRecord.status.in_(["present", "late"]),
        )
        .count()
        for item in sessions
    )
    return {
        "class_id": str(section.id),
        "class_name": section.name,
        "enrolled": enrolled,
        "average_attendance": round(attended / total_records * 100, 1) if total_records else 0.0,
    }
