import uuid
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import get_db
from app.main import app
from app.models.attendance import AttendanceRecord, AttendanceSession
from app.models.user import Base, Student, User, UserRole
from app.models.workflow import (
    AdviserAssignment,
    ClassSection,
    DocumentRequest,
    DocumentReview,
    DocumentSubmission,
    InterventionLevel,
    InterventionRecord,
    StudentCase,
    StudentEnrollment,
    Subject,
)
from app.utils.jwt import create_access_token


def make_test_client(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path}/workflow-rbac.db",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    return client, TestingSession


def auth_header(user: User) -> dict[str, str]:
    token = create_access_token({"sub": str(user.id), "email": user.email, "role": user.role.value})
    return {"Authorization": f"Bearer {token}"}


def seed_users(db):
    users = {}
    specs = [
        ("202611001", "student@test.local", UserRole.student, "Faith", "Manada"),
        ("TCH-001", "teacher@test.local", UserRole.teacher, "Dylan", "Mejor"),
        ("ADV-001", "adviser@test.local", UserRole.adviser, "Kyla", "Palenzuela"),
        ("GDN-001", "guidance@test.local", UserRole.guidance, "May", "Jingco"),
        ("REG-001", "registrar@test.local", UserRole.registrar, "Angel", "Cruz"),
        ("PRI-001", "principal@test.local", UserRole.principal, "Chris", "Mendones"),
        ("ADM-001", "admin@test.local", UserRole.admin, "System", "Admin"),
    ]
    for acc_id, email, role, first, last in specs:
        u = User(
            account_id=acc_id,
            email=email,
            password_hash="hashed",
            role=role,
            first_name=first,
            last_name=last,
            is_active=True,
        )
        db.add(u)
        db.flush()
        users[role.value] = u
    db.add(
        Student(
            user_id=users["student"].id,
            student_id_number="202611001",
            grade_level="12",
            section="STEM Alpha",
            strand="STEM",
        )
    )
    db.commit()
    return users


def test_guidance_issues_admission_slip_and_registrar_cannot(tmp_path):
    client, Session = make_test_client(tmp_path)
    try:
        with Session() as db:
            users = seed_users(db)
            section = ClassSection(name="Grade 12 STEM Alpha", grade_level="12", strand="STEM", section="Alpha")
            subject = Subject(code="GP2", name="General Physics 2")
            db.add_all([section, subject])
            db.flush()
            db.add(AdviserAssignment(adviser_id=users["adviser"].id, class_section_id=section.id))
            db.add(
                InterventionLevel(
                    level=1,
                    name="Level 1 Conference",
                    description="Initial conference",
                    is_configured=True,
                )
            )
            att_session = AttendanceSession(
                teacher_id=users["teacher"].id,
                class_section_id=section.id,
                subject_id=subject.id,
                class_name=section.name,
                subject_name=subject.name,
                academic_year="2026-2027",
                grading_period="1st Semester",
                status="closed",
            )
            db.add(att_session)
            db.flush()
            rec = AttendanceRecord(session_id=att_session.id, student_id=users["student"].id, status="absent")
            db.add(rec)
            db.flush()

            case = StudentCase(
                student_id=users["student"].id,
                subject_id=subject.id,
                class_section_id=section.id,
                teacher_id=users["teacher"].id,
                adviser_id=users["adviser"].id,
                guidance_id=users["guidance"].id,
                trigger_record_id=rec.id,
                academic_year="2026-2027",
                absence_count=2,
                status="under_guidance_review",
                adviser_remarks="Verified absence",
            )
            db.add(case)
            db.flush()

            doc_req = DocumentRequest(
                case_id=case.id,
                student_id=users["student"].id,
                category="Medical Certificate",
                requested_by=users["adviser"].id,
                requires_guidance_review=True,
                is_required=True,
            )
            db.add(doc_req)
            db.flush()

            sub = DocumentSubmission(
                request_id=doc_req.id,
                case_id=case.id,
                student_id=users["student"].id,
                original_filename="med.pdf",
                storage_path="documents/test.pdf",
                version=1,
                status="accepted",
            )
            db.add(sub)
            db.flush()
            db.add(
                DocumentReview(
                    submission_id=sub.id,
                    stage="adviser",
                    decision="accepted",
                    reviewer_id=users["adviser"].id,
                    remarks="OK",
                )
            )
            db.add(
                InterventionRecord(
                    case_id=case.id,
                    level=1,
                    activity="Student counseling conducted",
                    outcome="Agreed to attend classes",
                    conducted_by=users["guidance"].id,
                )
            )
            db.commit()
            case_id = str(case.id)

        # Registrar / Admin must NOT be able to issue Admission Slips or view confidential cases
        res_reg = client.post(
            "/api/admission-slips/",
            json={"case_id": case_id},
            headers=auth_header(users["registrar"]),
        )
        assert res_reg.status_code == 403

        res_reg_cases = client.get("/api/cases/", headers=auth_header(users["registrar"]))
        assert res_reg_cases.status_code == 403

        # Guidance issues the Admission Slip successfully
        res_gdn = client.post(
            "/api/admission-slips/",
            json={"case_id": case_id},
            headers=auth_header(users["guidance"]),
        )
        assert res_gdn.status_code == 200
        slip_data = res_gdn.json()
        assert slip_data["status"] == "issued"

        # Student can view their own issued slip
        res_student = client.get("/api/admission-slips/", headers=auth_header(users["student"]))
        assert res_student.status_code == 200
        assert len(res_student.json()) == 1
    finally:
        app.dependency_overrides.clear()


def test_registrar_admin_academics_and_adviser_roster_rbac(tmp_path):
    client, Session = make_test_client(tmp_path)
    try:
        with Session() as db:
            users = seed_users(db)

        # Student cannot create sections or view users
        assert client.post(
            "/api/academics/sections",
            json={"grade_level": "12", "strand": "STEM", "section": "Beta"},
            headers=auth_header(users["student"]),
        ).status_code == 403

        assert client.get("/api/users/", headers=auth_header(users["student"])).status_code == 403

        # Registrar creates section, subject, schedule, and enrolls student
        sec_res = client.post(
            "/api/academics/sections",
            json={"grade_level": "12", "strand": "STEM", "section": "Beta"},
            headers=auth_header(users["registrar"]),
        )
        assert sec_res.status_code == 201
        sec_id = sec_res.json()["id"]

        subj_res = client.post(
            "/api/academics/subjects",
            json={"code": "PR2", "name": "Practical Research 2"},
            headers=auth_header(users["registrar"]),
        )
        assert subj_res.status_code == 201
        subj_id = subj_res.json()["id"]

        sched_res = client.post(
            "/api/academics/schedules",
            json={
                "teacher_id": str(users["teacher"].id),
                "class_section_id": sec_id,
                "subject_id": subj_id,
            },
            headers=auth_header(users["registrar"]),
        )
        assert sched_res.status_code == 201

        enroll_res = client.post(
            "/api/academics/enrollments",
            json={
                "student_id": str(users["student"].id),
                "class_section_id": sec_id,
                "subject_id": subj_id,
            },
            headers=auth_header(users["registrar"]),
        )
        assert enroll_res.status_code == 201

        adv_assign = client.post(
            "/api/cases/adviser-assignments",
            json={"class_section_id": sec_id, "adviser_id": str(users["adviser"].id)},
            headers=auth_header(users["registrar"]),
        )
        assert adv_assign.status_code == 201

        # Adviser views their assigned section roster
        roster_res = client.get("/api/academics/my-section", headers=auth_header(users["adviser"]))
        assert roster_res.status_code == 200
        roster = roster_res.json()
        assert len(roster["sections"]) == 1
        assert len(roster["students"]) == 1
        assert roster["students"][0]["student_number"] == "202611001"
    finally:
        app.dependency_overrides.clear()
