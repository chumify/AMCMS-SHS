import hashlib
from datetime import datetime, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.attendance import AttendanceRecord, AttendanceSession, StudentQrToken
from app.models.user import Base, Student, User, UserRole
from app.models.workflow import (
    AdviserAssignment,
    ClassSection,
    StudentCase,
    StudentEnrollment,
    Subject,
    TeacherAssignment,
    UserNotification,
)
from app.routers.attendance import ScanRequest, issue_student_qr, submit_scan, _finalize_session


def make_db(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path}/qr-test.db",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, expire_on_commit=False)()


def make_attendance_fixture(db):
    student = User(
        account_id="202611001",
        email="student@test.local",
        password_hash="hash",
        role=UserRole.student,
        first_name="Faith",
        last_name="Manada",
        is_active=True,
    )
    teacher = User(
        account_id="TCH-001",
        email="teacher@test.local",
        password_hash="hash",
        role=UserRole.teacher,
        first_name="Dylan",
        last_name="Mejor",
        is_active=True,
    )
    db.add_all([student, teacher])
    db.flush()

    student_profile = Student(
        user_id=student.id,
        student_id_number="202611001",
        grade_level="12",
        section="STEM Alpha",
        strand="STEM",
    )
    section = ClassSection(
        name="Grade 12 STEM Alpha",
        grade_level="12",
        section="Alpha",
        strand="STEM",
    )
    subject = Subject(code="GP2", name="General Physics 2")
    db.add_all([student_profile, section, subject])
    db.flush()

    db.add(TeacherAssignment(
        teacher_id=teacher.id,
        class_section_id=section.id,
        subject_id=subject.id,
        academic_year="2026-2027",
        grading_period="1st Semester",
    ))
    db.add(StudentEnrollment(
        student_id=student.id,
        class_section_id=section.id,
        subject_id=subject.id,
        academic_year="2026-2027",
        grading_period="1st Semester",
        is_active=True,
    ))
    session = AttendanceSession(
        teacher_id=teacher.id,
        class_section_id=section.id,
        subject_id=subject.id,
        class_name=section.name,
        subject_name=subject.name,
        academic_year="2026-2027",
        grading_period="1st Semester",
        status="active",
    )
    db.add(session)
    db.commit()
    return student, teacher, session


def extract_raw_token(db, student):
    qr = db.query(StudentQrToken).filter(
        StudentQrToken.student_id == student.id,
        StudentQrToken.used_at.is_(None),
    ).one()
    return qr.token_hash


def test_issue_qr_and_revoke_previous_qr(tmp_path, monkeypatch):
    db = make_db(tmp_path)
    student, _, _ = make_attendance_fixture(db)
    import app.routers.attendance as attendance

    monkeypatch.setattr(attendance, "generate_session_token", lambda: "first-known-token")
    first = issue_student_qr({"sub": str(student.id), "role": "student"}, db)

    monkeypatch.setattr(attendance, "generate_session_token", lambda: "second-known-token")
    second = issue_student_qr({"sub": str(student.id), "role": "student"}, db)

    active_hashes = db.query(StudentQrToken).filter(
        StudentQrToken.student_id == student.id,
        StudentQrToken.used_at.is_(None),
    ).all()

    assert first["qr_code"].startswith("data:image/png;base64,")
    assert second["qr_code"].startswith("data:image/png;base64,")
    assert len(active_hashes) == 1
    assert active_hashes[0].token_hash == hashlib.sha256(b"second-known-token").hexdigest()


def test_teacher_scan_records_present_and_token_cannot_replay(tmp_path, monkeypatch):
    db = make_db(tmp_path)
    student, teacher, session = make_attendance_fixture(db)
    import app.routers.attendance as attendance

    monkeypatch.setattr(attendance, "generate_session_token", lambda: "known-test-token")
    issue_student_qr({"sub": str(student.id), "role": "student"}, db)

    response = submit_scan(
        ScanRequest(session_id=session.id, qr_token="AMCMS:known-test-token"),
        {"sub": str(teacher.id), "role": "teacher"},
        db,
    )

    assert response["status"] == "present"
    assert db.query(AttendanceRecord).filter(
        AttendanceRecord.session_id == session.id,
        AttendanceRecord.student_id == student.id,
    ).count() == 1

    with pytest.raises(HTTPException) as replay:
        submit_scan(
            ScanRequest(session_id=session.id, qr_token="AMCMS:known-test-token"),
            {"sub": str(teacher.id), "role": "teacher"},
            db,
        )
    assert replay.value.status_code == 400


def test_finalize_absence_and_notify(tmp_path):
    db = make_db(tmp_path)
    student, teacher, session = make_attendance_fixture(db)

    issue_student_qr({"sub": str(student.id), "role": "student"}, db)

    _finalize_session(db, session, datetime.now(timezone.utc))

    attendance_record = db.query(AttendanceRecord).filter(
        AttendanceRecord.session_id == session.id,
        AttendanceRecord.student_id == student.id,
    ).one()
    assert attendance_record.status == "absent"

    notification = db.query(UserNotification).filter(
        UserNotification.user_id == student.id,
        UserNotification.message.like("%You were marked absent%"),
    ).one()
    assert notification is not None


def test_session_close_creates_absence_and_notifications(tmp_path):
    db = make_db(tmp_path)
    student, teacher, session = make_attendance_fixture(db)

    _finalize_session(db, session, datetime.now(timezone.utc))
    db.commit()

    absent = db.query(AttendanceRecord).filter(
        AttendanceRecord.session_id == session.id,
        AttendanceRecord.student_id == student.id,
    ).one()
    notifications = db.query(UserNotification).filter(
        UserNotification.entity_id == str(absent.id)
    ).all()

    assert absent.status == "absent"
    assert session.status == "closed"
    assert {item.user_id for item in notifications} == {student.id, teacher.id}
