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
from app.routers.attendance import (
    ScanRequest,
    _finalize_session,
    _session_response,
    get_records,
    issue_student_qr,
    submit_scan,
)
from app.services.workflow import evaluate_absence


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
    assert response["student_number"] == "202611001"
    assert response["year_level"] == "12"
    assert response["section"] == "STEM Alpha"
    assert db.query(AttendanceRecord).filter(
        AttendanceRecord.session_id == session.id,
        AttendanceRecord.student_id == student.id,
    ).count() == 1

    session_response = _session_response(session, db)
    assert session_response["attendees"][0]["student_number"] == "202611001"
    assert session_response["attendees"][0]["year_level"] == "12"
    assert session_response["attendees"][0]["section"] == "STEM Alpha"
    records_response = get_records(
        {"sub": str(teacher.id), "role": "teacher"},
        db,
    )
    assert records_response[0]["student_number"] == "202611001"
    assert records_response[0]["year_level"] == "12"
    assert records_response[0]["section"] == "STEM Alpha"

    with pytest.raises(HTTPException) as replay:
        submit_scan(
            ScanRequest(session_id=session.id, qr_token="AMCMS:known-test-token"),
            {"sub": str(teacher.id), "role": "teacher"},
            db,
        )
    assert replay.value.status_code == 400


def test_teacher_scan_rejects_student_outside_class_without_consuming_qr(tmp_path, monkeypatch):
    db = make_db(tmp_path)
    _, teacher, session = make_attendance_fixture(db)
    outsider = User(
        account_id="202611002",
        email="outsider@test.local",
        password_hash="hash",
        role=UserRole.student,
        first_name="Outside",
        last_name="Student",
        is_active=True,
    )
    db.add(outsider)
    db.flush()
    db.add(Student(
        user_id=outsider.id,
        student_id_number="202611002",
        grade_level="12",
        section="STEM Beta",
        strand="STEM",
    ))
    db.commit()

    import app.routers.attendance as attendance

    monkeypatch.setattr(attendance, "generate_session_token", lambda: "outsider-known-token")
    issue_student_qr({"sub": str(outsider.id), "role": "student"}, db)

    with pytest.raises(HTTPException) as rejected:
        submit_scan(
            ScanRequest(session_id=session.id, qr_token="AMCMS:outsider-known-token"),
            {"sub": str(teacher.id), "role": "teacher"},
            db,
        )

    assert rejected.value.status_code == 403
    assert "not enrolled" in rejected.value.detail
    qr = db.query(StudentQrToken).filter(StudentQrToken.student_id == outsider.id).one()
    assert qr.used_at is None
    assert db.query(AttendanceRecord).filter(
        AttendanceRecord.session_id == session.id,
        AttendanceRecord.student_id == outsider.id,
    ).count() == 0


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


def test_new_absence_referral_notifies_teacher(tmp_path):
    db = make_db(tmp_path)
    student, teacher, session = make_attendance_fixture(db)
    subject = db.query(Subject).filter(Subject.id == session.subject_id).one()
    previous_session = AttendanceSession(
        teacher_id=teacher.id,
        class_section_id=session.class_section_id,
        subject_id=session.subject_id,
        class_name=session.class_name,
        subject_name=session.subject_name,
        academic_year=session.academic_year,
        grading_period=session.grading_period,
        status="closed",
    )
    db.add(previous_session)
    db.flush()
    previous_absence = AttendanceRecord(
        session_id=previous_session.id,
        student_id=student.id,
        status="absent",
    )
    current_absence = AttendanceRecord(
        session_id=session.id,
        student_id=student.id,
        status="absent",
    )
    db.add_all([previous_absence, current_absence])
    db.flush()

    student_case = evaluate_absence(db, current_absence, session, student, subject)
    db.commit()

    assert student_case is not None
    teacher_notification = db.query(UserNotification).filter(
        UserNotification.user_id == teacher.id,
        UserNotification.event_type == "absence_referral",
    ).one()
    assert "adviser referral was created" in teacher_notification.message
