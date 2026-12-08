"""Idempotently create the AMCMS development demo accounts.

Run from the backend directory with: python -m app.seed_demo_accounts
"""

from __future__ import annotations

import argparse

from sqlalchemy import or_, text

from app.config import settings
from app.database import SessionLocal, engine
from app.database_migrations import upgrade_attendance_columns
from app.models.user import Base, Student, Teacher, User, UserRole
from app.models.workflow import (
    AdviserAssignment,
    ClassSection,
    InterventionLevel,
    StudentEnrollment,
    Subject,
    TeacherAssignment,
)
from app.services.supabase_auth import ensure_supabase_auth_user
from app.utils.security import hash_password, verify_password

DEMO_PASSWORD = "Password123!"

DEMO_ACCOUNTS = (
    {
        "account_id": "202611001",
        "email": "student@celtech.edu.ph",
        "first_name": "Faith",
        "last_name": "Manada",
        "role": UserRole.student,
        "student": {
            "student_id_number": "202611001",
            "grade_level": "12",
            "section": "STEM Alpha",
            "strand": "STEM",
        },
    },
    {
        "account_id": "TCH-001",
        "email": "teacher@celtech.edu.ph",
        "first_name": "Dylan",
        "last_name": "Mejor",
        "honorific": "Engr.",
        "role": UserRole.teacher,
        "department": "Science & Mathematics",
    },
    {
        "account_id": "ADV-001",
        "email": "adviser@celtech.edu.ph",
        "first_name": "Kyla",
        "last_name": "Palenzuela",
        "honorific": "Prof.",
        "role": UserRole.adviser,
        "adviser_section": "Grade 12 STEM Alpha",
    },
    {
        "account_id": "REG-001",
        "email": "registrar@celtech.edu.ph",
        "first_name": "Angel",
        "last_name": "Cruz",
        "role": UserRole.registrar,
    },
    {
        "account_id": "GDN-001",
        "email": "guidance@celtech.edu.ph",
        "first_name": "May",
        "last_name": "Jingco",
        "honorific": "Dr.",
        "role": UserRole.guidance,
    },
    {
        "account_id": "PRI-001",
        "email": "principal@celtech.edu.ph",
        "first_name": "Chris",
        "last_name": "Mendones",
        "honorific": "Dr.",
        "role": UserRole.principal,
    },
    {
        "account_id": "ADM-001",
        "email": "admin@celtech.edu.ph",
        "first_name": "System",
        "last_name": "Administrator",
        "role": UserRole.admin,
    },
)


def ensure_account_id_schema() -> None:
    """Create missing tables and add account IDs to an existing users table."""
    Base.metadata.create_all(bind=engine)
    upgrade_attendance_columns()
    if engine.dialect.name == "sqlite":
        return

    with engine.begin() as connection:
        connection.execute(
            text("ALTER TABLE users ADD COLUMN IF NOT EXISTS account_id VARCHAR(50)")
        )
        connection.execute(
            text("UPDATE users SET account_id = id::text WHERE account_id IS NULL")
        )
        connection.execute(
            text("ALTER TABLE users ALTER COLUMN account_id SET NOT NULL")
        )
        connection.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verified BOOLEAN "
                "NOT NULL DEFAULT FALSE"
            )
        )
        connection.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS must_change_password "
                "BOOLEAN NOT NULL DEFAULT FALSE"
            )
        )
        connection.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_account_id "
                "ON users (account_id)"
            )
        )


def seed_demo_accounts(reset_demo_passwords: bool = False) -> int:
    """Insert demo users and optionally reset demo passwords to the development default."""
    ensure_account_id_schema()
    created_count = 0

    with SessionLocal() as db:
        for account_data in DEMO_ACCOUNTS:
            account = (
                db.query(User)
                .filter(
                    or_(
                        User.account_id == account_data["account_id"],
                        User.email == account_data["email"],
                    )
                )
                .first()
            )

            if account is None:
                account = User(
                    account_id=account_data["account_id"],
                    email=account_data["email"],
                    password_hash=hash_password(DEMO_PASSWORD),
                    first_name=account_data["first_name"],
                    last_name=account_data["last_name"],
                    role=account_data["role"],
                    honorific=account_data.get("honorific"),
                    email_verified=False,
                    must_change_password=True,
                )
                db.add(account)
                db.flush()
                created_count += 1
            else:
                account.account_id = account_data["account_id"]
                account.first_name = account_data["first_name"]
                account.last_name = account_data["last_name"]
                account.role = account_data["role"]
                account.honorific = account_data.get("honorific")
                if reset_demo_passwords or verify_password(DEMO_PASSWORD, account.password_hash):
                    account.password_hash = hash_password(DEMO_PASSWORD)
                    account.must_change_password = True

            if "student" in account_data:
                student = (
                    db.query(Student)
                    .filter(Student.user_id == account.id)
                    .first()
                )
                if student is None:
                    db.add(Student(user_id=account.id, **account_data["student"]))
                else:
                    for field, value in account_data["student"].items():
                        setattr(student, field, value)

            if account_data["role"] in (UserRole.teacher, UserRole.adviser):
                teacher = (
                    db.query(Teacher)
                    .filter(Teacher.user_id == account.id)
                    .first()
                )
                if teacher is None:
                    db.add(
                        Teacher(
                            user_id=account.id,
                            department=account_data.get("department"),
                        )
                    )
                elif "department" in account_data:
                    teacher.department = account_data["department"]

        users = {item.account_id: item for item in db.query(User).all()}
        sections = {
            "Grade 12 STEM Alpha": db.query(ClassSection)
            .filter(ClassSection.name == "Grade 12 STEM Alpha")
            .first(),
        }
        if sections["Grade 12 STEM Alpha"] is None:
            sections["Grade 12 STEM Alpha"] = ClassSection(
                name="Grade 12 STEM Alpha", grade_level="12", strand="STEM", section="Alpha"
            )
            db.add(sections["Grade 12 STEM Alpha"])
        db.flush()

        subject_data = (
            ("GP2", "General Physics 2"),
            ("CALC", "Calculus & Analytics"),
            ("PR2", "Practical Research 2"),
        )
        subjects: list[Subject] = []
        for code, name in subject_data:
            subject = db.query(Subject).filter(Subject.code == code).first()
            if subject is None:
                subject = Subject(code=code, name=name)
                db.add(subject)
                db.flush()
            subjects.append(subject)

        student_user = users.get("202611001")
        teacher_user = users.get("TCH-001")
        if student_user and teacher_user:
            for subject in subjects:
                if not db.query(StudentEnrollment).filter(
                    StudentEnrollment.student_id == student_user.id,
                    StudentEnrollment.subject_id == subject.id,
                    StudentEnrollment.academic_year == "2026-2027",
                    StudentEnrollment.grading_period == "1st Semester",
                ).first():
                    db.add(
                        StudentEnrollment(
                            student_id=student_user.id,
                            class_section_id=sections["Grade 12 STEM Alpha"].id,
                            subject_id=subject.id,
                            academic_year="2026-2027",
                            grading_period="1st Semester",
                        )
                    )
                if not db.query(TeacherAssignment).filter(
                    TeacherAssignment.teacher_id == teacher_user.id,
                    TeacherAssignment.class_section_id == sections["Grade 12 STEM Alpha"].id,
                    TeacherAssignment.subject_id == subject.id,
                    TeacherAssignment.academic_year == "2026-2027",
                    TeacherAssignment.grading_period == "1st Semester",
                ).first():
                    db.add(
                        TeacherAssignment(
                            teacher_id=teacher_user.id,
                            class_section_id=sections["Grade 12 STEM Alpha"].id,
                            subject_id=subject.id,
                            academic_year="2026-2027",
                            grading_period="1st Semester",
                        )
                    )

        adviser_user = users.get("ADV-001")
        if adviser_user and not db.query(AdviserAssignment).filter(
            AdviserAssignment.adviser_id == adviser_user.id,
            AdviserAssignment.class_section_id == sections["Grade 12 STEM Alpha"].id,
        ).first():
            db.add(
                AdviserAssignment(
                    adviser_id=adviser_user.id,
                    class_section_id=sections["Grade 12 STEM Alpha"].id,
                )
            )

        for level in range(1, 5):
            if not db.query(InterventionLevel).filter(InterventionLevel.level == level).first():
                db.add(
                    InterventionLevel(
                        level=level,
                        name=f"Level {level} (Configure)",
                        description="Set this description from the Administrator portal based on the school's approved intervention policy.",
                        is_configured=False,
                    )
                )

        db.commit()

    if settings.AUTH_PROVIDER == "supabase":
        account_ids = [item["account_id"] for item in DEMO_ACCOUNTS]
        with SessionLocal() as db:
            for account in db.query(User).filter(User.account_id.in_(account_ids)).all():
                account.auth_user_id = ensure_supabase_auth_user(
                    account.email,
                    DEMO_PASSWORD,
                    account.account_id,
                )
            db.commit()

    return created_count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed or repair AMCMS demo accounts")
    parser.add_argument(
        "--reset-demo-passwords",
        action="store_true",
        help="Reset every demo account to Password123! and require a password change",
    )
    args = parser.parse_args()
    count = seed_demo_accounts(reset_demo_passwords=args.reset_demo_passwords)
    print(f"Demo account seed complete. {count} account(s) created.")
