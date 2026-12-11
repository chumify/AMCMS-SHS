"""Academic structure, schedules, enrollments, adviser roster, and system settings."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.middleware.auth import require_role
from app.models.attendance import AttendanceRecord, AttendanceSession
from app.models.user import Student, User
from app.models.workflow import (
    AdviserAssignment,
    ClassSection,
    StudentCase,
    StudentEnrollment,
    Subject,
    SystemSetting,
    TeacherAssignment,
)
from app.services.workflow import audit

router = APIRouter(prefix="/academics", tags=["Academics & Configuration"])


class SectionRequest(BaseModel):
    grade_level: str = Field(min_length=1, max_length=20)
    strand: str | None = Field(default=None, max_length=50)
    section: str = Field(min_length=1, max_length=50)
    name: str | None = Field(default=None, max_length=100)


class SubjectRequest(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=2, max_length=150)


class ScheduleRequest(BaseModel):
    teacher_id: uuid.UUID
    class_section_id: uuid.UUID
    subject_id: uuid.UUID
    academic_year: str = Field(default="2026-2027", min_length=4, max_length=20)
    grading_period: str = Field(default="1st Semester", min_length=1, max_length=40)


class EnrollmentRequest(BaseModel):
    student_id: uuid.UUID
    class_section_id: uuid.UUID
    subject_id: uuid.UUID
    academic_year: str = Field(default="2026-2027", min_length=4, max_length=20)
    grading_period: str = Field(default="1st Semester", min_length=1, max_length=40)


class SystemSettingsUpdate(BaseModel):
    late_threshold_minutes: int = Field(ge=1, le=60)
    qr_code_expiry_minutes: int = Field(ge=1, le=120)
    academic_year: str = Field(min_length=4, max_length=20)
    grading_period: str = Field(min_length=1, max_length=40)
    absence_referral_threshold: int = Field(default=2, ge=1, le=10)


@router.get("/sections")
def list_sections(
    current_user: dict = Depends(require_role("admin", "registrar", "principal")),
    db: Session = Depends(get_db),
):
    sections = db.query(ClassSection).order_by(ClassSection.grade_level, ClassSection.name).all()
    advisers = {
        row[0]: row[1]
        for row in db.query(AdviserAssignment.class_section_id, User)
        .join(User, User.id == AdviserAssignment.adviser_id)
        .all()
    }
    return [
        {
            "id": str(item.id),
            "name": item.name,
            "grade_level": item.grade_level,
            "strand": item.strand,
            "section": item.section,
            "adviser_name": (
                f"{advisers[item.id].honorific + ' ' if advisers[item.id].honorific else ''}"
                f"{advisers[item.id].first_name} {advisers[item.id].last_name}"
                if item.id in advisers
                else None
            ),
            "enrolled_students": db.query(StudentEnrollment.student_id)
            .filter(
                StudentEnrollment.class_section_id == item.id,
                StudentEnrollment.is_active.is_(True),
            )
            .distinct()
            .count(),
        }
        for item in sections
    ]


@router.post("/sections", status_code=status.HTTP_201_CREATED)
def create_section(
    data: SectionRequest,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    display_name = (
        data.name.strip()
        if data.name and data.name.strip()
        else f"Grade {data.grade_level.strip()} {data.strand.strip() + ' ' if data.strand else ''}{data.section.strip()}"
    )
    if db.query(ClassSection).filter(func.lower(ClassSection.name) == display_name.lower()).first():
        raise HTTPException(status_code=409, detail="A class section with that name already exists.")
    item = ClassSection(
        name=display_name,
        grade_level=data.grade_level.strip(),
        strand=data.strand.strip() if data.strand else None,
        section=data.section.strip(),
    )
    db.add(item)
    db.flush()
    audit(
        db,
        uuid.UUID(str(current_user["sub"])),
        "section_created",
        "class_section",
        item.id,
        item.name,
    )
    db.commit()
    db.refresh(item)
    return {
        "id": str(item.id),
        "name": item.name,
        "grade_level": item.grade_level,
        "strand": item.strand,
        "section": item.section,
    }


@router.put("/sections/{section_id}")
def update_section(
    section_id: uuid.UUID,
    data: SectionRequest,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    item = db.query(ClassSection).filter(ClassSection.id == section_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Class section not found.")
    display_name = (
        data.name.strip()
        if data.name and data.name.strip()
        else f"Grade {data.grade_level.strip()} {data.strand.strip() + ' ' if data.strand else ''}{data.section.strip()}"
    )
    duplicate = db.query(ClassSection).filter(
        func.lower(ClassSection.name) == display_name.lower(),
        ClassSection.id != item.id,
    ).first()
    if duplicate:
        raise HTTPException(status_code=409, detail="Another class section already uses that name.")
    item.name = display_name
    item.grade_level = data.grade_level.strip()
    item.strand = data.strand.strip() if data.strand else None
    item.section = data.section.strip()
    audit(db, uuid.UUID(str(current_user["sub"])), "section_updated", "class_section", item.id, item.name)
    db.commit()
    db.refresh(item)
    return {
        "id": str(item.id),
        "name": item.name,
        "grade_level": item.grade_level,
        "strand": item.strand,
        "section": item.section,
    }


@router.get("/subjects")
def list_subjects(
    current_user: dict = Depends(require_role("admin", "registrar", "principal", "teacher", "adviser")),
    db: Session = Depends(get_db),
):
    subjects = db.query(Subject).order_by(Subject.code, Subject.name).all()
    return [{"id": str(item.id), "code": item.code, "name": item.name} for item in subjects]


@router.post("/subjects", status_code=status.HTTP_201_CREATED)
def create_subject(
    data: SubjectRequest,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    code = data.code.strip().upper()
    name = data.name.strip()
    if db.query(Subject).filter(
        (func.upper(Subject.code) == code) | (func.lower(Subject.name) == name.lower())
    ).first():
        raise HTTPException(status_code=409, detail="A subject with that code or name already exists.")
    item = Subject(code=code, name=name)
    db.add(item)
    db.flush()
    audit(db, uuid.UUID(str(current_user["sub"])), "subject_created", "subject", item.id, f"{code} - {name}")
    db.commit()
    db.refresh(item)
    return {"id": str(item.id), "code": item.code, "name": item.name}


@router.put("/subjects/{subject_id}")
def update_subject(
    subject_id: uuid.UUID,
    data: SubjectRequest,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    item = db.query(Subject).filter(Subject.id == subject_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Subject not found.")
    code = data.code.strip().upper()
    name = data.name.strip()
    duplicate = db.query(Subject).filter(
        ((func.upper(Subject.code) == code) | (func.lower(Subject.name) == name.lower())),
        Subject.id != item.id,
    ).first()
    if duplicate:
        raise HTTPException(status_code=409, detail="Another subject already uses that code or name.")
    item.code = code
    item.name = name
    audit(db, uuid.UUID(str(current_user["sub"])), "subject_updated", "subject", item.id, f"{code} - {name}")
    db.commit()
    db.refresh(item)
    return {"id": str(item.id), "code": item.code, "name": item.name}


@router.get("/schedules")
def list_schedules(
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(TeacherAssignment, User, ClassSection, Subject)
        .join(User, User.id == TeacherAssignment.teacher_id)
        .join(ClassSection, ClassSection.id == TeacherAssignment.class_section_id)
        .join(Subject, Subject.id == TeacherAssignment.subject_id)
        .order_by(ClassSection.name, Subject.name)
        .all()
    )
    teachers = (
        db.query(User)
        .filter(User.role == "teacher", User.is_active.is_(True))
        .order_by(User.last_name, User.first_name)
        .all()
    )
    sections = db.query(ClassSection).order_by(ClassSection.name).all()
    subjects = db.query(Subject).order_by(Subject.name).all()
    return {
        "schedules": [
            {
                "id": str(assignment.id),
                "teacher_id": str(teacher.id),
                "teacher_name": f"{teacher.honorific + ' ' if teacher.honorific else ''}{teacher.first_name} {teacher.last_name}",
                "class_section_id": str(section.id),
                "class_name": section.name,
                "subject_id": str(subject.id),
                "subject_code": subject.code,
                "subject_name": subject.name,
                "academic_year": assignment.academic_year,
                "grading_period": assignment.grading_period,
            }
            for assignment, teacher, section, subject in rows
        ],
        "teachers": [
            {
                "id": str(t.id),
                "name": f"{t.honorific + ' ' if t.honorific else ''}{t.first_name} {t.last_name}",
                "account_id": t.account_id,
            }
            for t in teachers
        ],
        "sections": [{"id": str(s.id), "name": s.name} for s in sections],
        "subjects": [{"id": str(sub.id), "code": sub.code, "name": sub.name} for sub in subjects],
    }


@router.post("/schedules", status_code=status.HTTP_201_CREATED)
def create_schedule(
    data: ScheduleRequest,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    teacher = db.query(User).filter(User.id == data.teacher_id, User.role == "teacher", User.is_active.is_(True)).first()
    section = db.query(ClassSection).filter(ClassSection.id == data.class_section_id).first()
    subject = db.query(Subject).filter(Subject.id == data.subject_id).first()
    if not teacher or not section or not subject:
        raise HTTPException(status_code=404, detail="Select a valid active teacher, class section, and subject.")
    existing = db.query(TeacherAssignment).filter(
        TeacherAssignment.teacher_id == teacher.id,
        TeacherAssignment.class_section_id == section.id,
        TeacherAssignment.subject_id == subject.id,
        TeacherAssignment.academic_year == data.academic_year.strip(),
        TeacherAssignment.grading_period == data.grading_period.strip(),
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="This class schedule assignment already exists.")

    assignment = TeacherAssignment(
        teacher_id=teacher.id,
        class_section_id=section.id,
        subject_id=subject.id,
        academic_year=data.academic_year.strip(),
        grading_period=data.grading_period.strip(),
    )
    db.add(assignment)
    db.flush()
    audit(
        db,
        uuid.UUID(str(current_user["sub"])),
        "schedule_assigned",
        "teacher_assignment",
        assignment.id,
        f"teacher={teacher.account_id}; section={section.name}; subject={subject.code}",
    )
    db.commit()
    db.refresh(assignment)
    return {
        "id": str(assignment.id),
        "teacher_id": str(teacher.id),
        "teacher_name": f"{teacher.honorific + ' ' if teacher.honorific else ''}{teacher.first_name} {teacher.last_name}",
        "class_section_id": str(section.id),
        "class_name": section.name,
        "subject_id": str(subject.id),
        "subject_code": subject.code,
        "subject_name": subject.name,
        "academic_year": assignment.academic_year,
        "grading_period": assignment.grading_period,
    }


@router.delete("/schedules/{assignment_id}")
def delete_schedule(
    assignment_id: uuid.UUID,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    assignment = db.query(TeacherAssignment).filter(TeacherAssignment.id == assignment_id).first()
    if assignment is None:
        raise HTTPException(status_code=404, detail="Schedule assignment not found.")
    audit(db, uuid.UUID(str(current_user["sub"])), "schedule_removed", "teacher_assignment", assignment.id)
    db.delete(assignment)
    db.commit()
    return {"id": str(assignment_id), "removed": True}


@router.get("/enrollments")
def list_enrollments(
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(StudentEnrollment, User, ClassSection, Subject)
        .join(User, User.id == StudentEnrollment.student_id)
        .join(ClassSection, ClassSection.id == StudentEnrollment.class_section_id)
        .join(Subject, Subject.id == StudentEnrollment.subject_id)
        .filter(StudentEnrollment.is_active.is_(True))
        .order_by(ClassSection.name, User.last_name, Subject.name)
        .all()
    )
    return [
        {
            "id": str(enrollment.id),
            "student_id": str(student.id),
            "student_name": f"{student.first_name} {student.last_name}",
            "account_id": student.account_id,
            "class_section_id": str(section.id),
            "class_name": section.name,
            "subject_id": str(subject.id),
            "subject_name": subject.name,
            "academic_year": enrollment.academic_year,
            "grading_period": enrollment.grading_period,
        }
        for enrollment, student, section, subject in rows
    ]


@router.post("/enrollments", status_code=status.HTTP_201_CREATED)
def create_enrollment(
    data: EnrollmentRequest,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    student = db.query(User).filter(User.id == data.student_id, User.role == "student", User.is_active.is_(True)).first()
    section = db.query(ClassSection).filter(ClassSection.id == data.class_section_id).first()
    subject = db.query(Subject).filter(Subject.id == data.subject_id).first()
    if not student or not section or not subject:
        raise HTTPException(status_code=404, detail="Select an active student, section, and subject.")
    existing = db.query(StudentEnrollment).filter(
        StudentEnrollment.student_id == student.id,
        StudentEnrollment.subject_id == subject.id,
        StudentEnrollment.academic_year == data.academic_year.strip(),
        StudentEnrollment.grading_period == data.grading_period.strip(),
    ).first()
    if existing:
        existing.class_section_id = section.id
        existing.is_active = True
        enrollment = existing
    else:
        enrollment = StudentEnrollment(
            student_id=student.id,
            class_section_id=section.id,
            subject_id=subject.id,
            academic_year=data.academic_year.strip(),
            grading_period=data.grading_period.strip(),
            is_active=True,
        )
        db.add(enrollment)
    db.flush()
    audit(
        db,
        uuid.UUID(str(current_user["sub"])),
        "student_enrolled",
        "student_enrollment",
        enrollment.id,
        f"student={student.account_id}; section={section.name}; subject={subject.code}",
    )
    db.commit()
    return {"id": str(enrollment.id), "enrolled": True}


@router.delete("/enrollments/{enrollment_id}")
def delete_enrollment(
    enrollment_id: uuid.UUID,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    enrollment = db.query(StudentEnrollment).filter(StudentEnrollment.id == enrollment_id).first()
    if enrollment is None:
        raise HTTPException(status_code=404, detail="Enrollment record not found.")
    enrollment.is_active = False
    audit(db, uuid.UUID(str(current_user["sub"])), "enrollment_removed", "student_enrollment", enrollment.id)
    db.commit()
    return {"id": str(enrollment_id), "removed": True}


@router.get("/my-section")
def get_adviser_section_roster(
    current_user: dict = Depends(require_role("adviser")),
    db: Session = Depends(get_db),
):
    """Return the Class Adviser's assigned sections and enrolled student roster."""
    adviser_id = uuid.UUID(str(current_user["sub"]))
    sections = (
        db.query(ClassSection)
        .join(AdviserAssignment, AdviserAssignment.class_section_id == ClassSection.id)
        .filter(AdviserAssignment.adviser_id == adviser_id)
        .order_by(ClassSection.name)
        .all()
    )
    if not sections:
        return {"sections": [], "students": []}

    section_ids = [s.id for s in sections]
    enrollment_rows = (
        db.query(StudentEnrollment, User, Student, ClassSection, Subject)
        .join(User, User.id == StudentEnrollment.student_id)
        .outerjoin(Student, Student.user_id == User.id)
        .join(ClassSection, ClassSection.id == StudentEnrollment.class_section_id)
        .join(Subject, Subject.id == StudentEnrollment.subject_id)
        .filter(
            StudentEnrollment.class_section_id.in_(section_ids),
            StudentEnrollment.is_active.is_(True),
            User.is_active.is_(True),
        )
        .order_by(User.last_name, User.first_name)
        .all()
    )

    students_map: dict[uuid.UUID, dict] = {}
    for _, student_user, student_profile, section, subject in enrollment_rows:
        entry = students_map.setdefault(
            student_user.id,
            {
                "id": str(student_user.id),
                "account_id": student_user.account_id,
                "student_number": student_profile.student_id_number if student_profile else student_user.account_id,
                "name": f"{student_user.first_name} {student_user.last_name}",
                "email": student_user.email,
                "grade_level": student_profile.grade_level if student_profile else section.grade_level,
                "strand": student_profile.strand if student_profile else section.strand,
                "section": student_profile.section if student_profile else section.section,
                "class_name": section.name,
                "subjects": [],
            },
        )
        if subject.name not in entry["subjects"]:
            entry["subjects"].append(subject.name)

    student_ids = list(students_map.keys())
    records_by_student: dict[uuid.UUID, list[tuple[str, str]]] = {sid: [] for sid in student_ids}
    if student_ids:
        att_rows = (
            db.query(AttendanceRecord.student_id, AttendanceRecord.status, AttendanceSession.subject_name)
            .join(AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id)
            .filter(
                AttendanceRecord.student_id.in_(student_ids),
                AttendanceSession.class_section_id.in_(section_ids),
            )
            .all()
        )
        for sid, rec_status, subj_name in att_rows:
            records_by_student[sid].append((rec_status, subj_name))

    case_counts: dict[uuid.UUID, int] = {sid: 0 for sid in student_ids}
    if student_ids:
        for c in db.query(StudentCase).filter(StudentCase.student_id.in_(student_ids)).all():
            case_counts[c.student_id] = case_counts.get(c.student_id, 0) + 1

    for sid, entry in students_map.items():
        recs = records_by_student.get(sid, [])
        total = len(recs)
        present = sum(1 for st, _ in recs if st == "present")
        late = sum(1 for st, _ in recs if st == "late")
        absent = sum(1 for st, _ in recs if st in {"absent", "excused"})
        entry["total_sessions"] = total
        entry["present"] = present
        entry["late"] = late
        entry["absent"] = absent
        entry["attendance_rate"] = round(((present + late) / total) * 100, 1) if total else 100.0
        entry["active_cases"] = case_counts.get(sid, 0)

    return {
        "sections": [
            {"id": str(s.id), "name": s.name, "grade_level": s.grade_level, "strand": s.strand, "section": s.section}
            for s in sections
        ],
        "students": list(students_map.values()),
    }


@router.get("/settings")
def get_system_settings(
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    stored = {row.key: row.value for row in db.query(SystemSetting).all()}
    return {
        "late_threshold_minutes": int(stored.get("late_threshold_minutes", settings.LATE_THRESHOLD_MINUTES)),
        "qr_code_expiry_minutes": int(stored.get("qr_code_expiry_minutes", settings.QR_CODE_EXPIRY_MINUTES)),
        "academic_year": stored.get("academic_year", "2026-2027"),
        "grading_period": stored.get("grading_period", "1st Semester"),
        "absence_referral_threshold": int(stored.get("absence_referral_threshold", 2)),
    }


@router.put("/settings")
def update_system_settings(
    data: SystemSettingsUpdate,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    payload = {
        "late_threshold_minutes": str(data.late_threshold_minutes),
        "qr_code_expiry_minutes": str(data.qr_code_expiry_minutes),
        "academic_year": data.academic_year.strip(),
        "grading_period": data.grading_period.strip(),
        "absence_referral_threshold": str(data.absence_referral_threshold),
    }
    for key, val in payload.items():
        row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
        if row is None:
            db.add(SystemSetting(key=key, value=val))
        else:
            row.value = val

    # Update live settings in current process as well
    settings.LATE_THRESHOLD_MINUTES = data.late_threshold_minutes
    settings.QR_CODE_EXPIRY_MINUTES = data.qr_code_expiry_minutes

    audit(
        db,
        uuid.UUID(str(current_user["sub"])),
        "system_settings_updated",
        "system_settings",
        "global",
        f"late={data.late_threshold_minutes}m; qr_expiry={data.qr_code_expiry_minutes}m; ay={data.academic_year}",
    )
    db.commit()
    return {
        "late_threshold_minutes": data.late_threshold_minutes,
        "qr_code_expiry_minutes": data.qr_code_expiry_minutes,
        "academic_year": data.academic_year.strip(),
        "grading_period": data.grading_period.strip(),
        "absence_referral_threshold": data.absence_referral_threshold,
    }
