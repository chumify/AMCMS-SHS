"""Users router for CRUD operations on user accounts."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from gotrue.errors import AuthApiError
from pydantic import BaseModel, Field
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db, get_supabase_admin
from app.middleware.auth import get_current_user, require_role
from app.models.user import AuthActionToken, Student, Teacher, User, UserRole
from app.schemas.user import EmailUpdateRequest, UserResponse
from app.services.workflow import audit
from app.utils.email import EMAIL_CODE_RESEND_SECONDS, issue_account_token
from app.utils.security import hash_password

router = APIRouter(prefix="/users", tags=["Users"])


class AdminUserCreateRequest(BaseModel):
    account_id: str = Field(min_length=2, max_length=50)
    email: str = Field(min_length=5, max_length=255)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    honorific: str | None = Field(default=None, max_length=20)
    role: UserRole
    password: str = Field(default="Password123!", min_length=8, max_length=128)
    grade_level: str | None = Field(default=None, max_length=20)
    section: str | None = Field(default=None, max_length=50)
    strand: str | None = Field(default=None, max_length=50)
    department: str | None = Field(default=None, max_length=100)


class AdminUserUpdateRequest(BaseModel):
    email: str | None = Field(default=None, min_length=5, max_length=255)
    account_id: str | None = Field(default=None, min_length=2, max_length=50)
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    honorific: str | None = Field(default=None, max_length=20)
    role: UserRole | None = None
    is_active: bool | None = None
    grade_level: str | None = Field(default=None, max_length=20)
    section: str | None = Field(default=None, max_length=50)
    strand: str | None = Field(default=None, max_length=50)
    department: str | None = Field(default=None, max_length=100)


class AdminResetPasswordRequest(BaseModel):
    new_password: str = Field(default="Password123!", min_length=8, max_length=128)


def _serialize_user(item: User) -> dict:
    return {
        "id": str(item.id),
        "account_id": item.account_id,
        "email": item.email,
        "first_name": item.first_name,
        "last_name": item.last_name,
        "honorific": item.honorific,
        "role": item.role.value,
        "is_active": item.is_active,
        "email_verified": item.email_verified,
        "must_change_password": item.must_change_password,
        "student_id_number": item.student.student_id_number if item.student else None,
        "grade_level": item.student.grade_level if item.student else None,
        "section": item.student.section if item.student else None,
        "strand": item.student.strand if item.student else None,
        "department": item.teacher.department if item.teacher else None,
    }


@router.get("/")
def list_users(
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    """List provisioned users for Registrar / System Administrator management."""
    users = db.query(User).order_by(User.role, User.last_name, User.first_name).limit(1000).all()
    return [_serialize_user(item) for item in users]


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_user(
    data: AdminUserCreateRequest,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    """Provision a new school-managed user account with assigned role."""
    account_id = data.account_id.strip().upper()
    email = data.email.strip().lower()
    if db.query(User).filter(
        or_(User.account_id == account_id, func.lower(User.email) == email)
    ).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with that Account ID or email already exists.",
        )

    new_user = User(
        account_id=account_id,
        email=email,
        first_name=data.first_name.strip(),
        last_name=data.last_name.strip(),
        honorific=data.honorific.strip() if data.honorific else None,
        role=data.role,
        password_hash=hash_password(data.password),
        must_change_password=True,
        email_verified=False,
        is_active=True,
    )
    db.add(new_user)
    db.flush()

    if data.role == UserRole.student:
        db.add(
            Student(
                user_id=new_user.id,
                student_id_number=account_id,
                grade_level=data.grade_level or "12",
                section=data.section or "STEM Alpha",
                strand=data.strand or "STEM",
            )
        )
    elif data.role in (UserRole.teacher, UserRole.adviser):
        db.add(
            Teacher(
                user_id=new_user.id,
                department=data.department or "Senior High School",
            )
        )

    audit(
        db,
        uuid.UUID(str(current_user["sub"])),
        "user_created",
        "user",
        new_user.id,
        f"account_id={account_id}; role={data.role.value}",
    )
    db.commit()
    db.refresh(new_user)
    return _serialize_user(new_user)


@router.get("/me", response_model=UserResponse)
def get_current_user_profile(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the profile of the currently authenticated user."""
    user = db.query(User).filter(User.id == uuid.UUID(current_user["sub"])).first()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found.")
    return user


@router.put("/me/email")
def update_my_email(
    request: EmailUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Save a profile email and send a verification link to the new address."""
    user = db.query(User).filter(User.id == uuid.UUID(current_user["sub"])).first()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found.")

    new_email = str(request.email).lower()
    email_changed = new_email != user.email.lower()
    existing_email = (
        db.query(User)
        .filter(func.lower(User.email) == new_email, User.id != user.id)
        .first()
    )
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That email address is already associated with another account.",
        )

    if email_changed or not user.email_verified:
        resend_cutoff = datetime.now(timezone.utc) - timedelta(seconds=EMAIL_CODE_RESEND_SECONDS)
        recent_code = (
            db.query(AuthActionToken)
            .filter(
                AuthActionToken.user_id == user.id,
                AuthActionToken.purpose == "email_verification",
                AuthActionToken.used_at.is_(None),
                AuthActionToken.created_at > resend_cutoff,
            )
            .first()
        )
        if recent_code:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="A verification code was sent recently. Wait one minute before requesting another.",
            )

    user.email = new_email
    if email_changed:
        user.email_verified = False
        if settings.AUTH_PROVIDER == "supabase":
            if not user.auth_user_id:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="This account is not linked to Supabase Auth.",
                )
            try:
                get_supabase_admin().auth.admin.update_user_by_id(
                    user.auth_user_id,
                    {"email": new_email, "email_confirm": False},
                )
            except AuthApiError as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Unable to update the Supabase Auth email.",
                ) from exc
            except httpx.HTTPError as exc:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Supabase Auth is temporarily unavailable.",
                ) from exc

    try:
        if not user.email_verified:
            issue_account_token(db, user, "email_verification")
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That email address is already associated with another account.",
        ) from exc

    return {
        "email": user.email,
        "email_verified": user.email_verified,
        "message": (
            "A verification link was sent to your email."
            if not user.email_verified
            else "Email address is already verified."
        ),
    }


@router.get("/{user_id}")
def get_user(
    user_id: uuid.UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve details for a single user by ID."""
    user_role = current_user.get("role")
    current_sub = current_user.get("sub")

    if user_role not in ["admin", "registrar"] and str(current_sub) != str(user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access restricted: You may only view your own user account profile.",
        )

    target = db.query(User).filter(User.id == user_id).first()
    if target is None:
        raise HTTPException(status_code=404, detail="User account not found.")
    return _serialize_user(target)


@router.put("/{user_id}")
def update_user(
    user_id: uuid.UUID,
    data: AdminUserUpdateRequest,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    """Update an existing user's details, role, or student section information."""
    target = db.query(User).filter(User.id == user_id).first()
    if target is None:
        raise HTTPException(status_code=404, detail="User account not found.")

    actor_id = str(current_user.get("sub"))
    if str(target.id) == actor_id:
        if data.is_active is False:
            raise HTTPException(status_code=409, detail="You cannot deactivate your own active account.")
        if data.role is not None and data.role != target.role:
            raise HTTPException(status_code=409, detail="You cannot change your own assigned role.")

    if data.email is not None:
        normalized_email = data.email.strip().lower()
        duplicate = db.query(User).filter(func.lower(User.email) == normalized_email, User.id != target.id).first()
        if duplicate:
            raise HTTPException(status_code=409, detail="Email is already in use by another account.")
        target.email = normalized_email
    if data.account_id is not None:
        normalized_id = data.account_id.strip().upper()
        duplicate_id = db.query(User).filter(User.account_id == normalized_id, User.id != target.id).first()
        if duplicate_id:
            raise HTTPException(status_code=409, detail="Account ID is already in use.")
        target.account_id = normalized_id
    if data.first_name is not None:
        target.first_name = data.first_name.strip()
    if data.last_name is not None:
        target.last_name = data.last_name.strip()
    if data.honorific is not None:
        target.honorific = data.honorific.strip() or None
    if data.role is not None:
        target.role = data.role
    if data.is_active is not None:
        target.is_active = data.is_active

    if target.role == UserRole.student:
        student = db.query(Student).filter(Student.user_id == target.id).first()
        if student is None:
            student = Student(
                user_id=target.id,
                student_id_number=target.account_id,
                grade_level=data.grade_level or "12",
                section=data.section or "STEM Alpha",
                strand=data.strand or "STEM",
            )
            db.add(student)
        else:
            if data.account_id is not None:
                student.student_id_number = target.account_id
            if data.grade_level is not None:
                student.grade_level = data.grade_level
            if data.section is not None:
                student.section = data.section
            if data.strand is not None:
                student.strand = data.strand

    if data.department is not None and target.role in (UserRole.teacher, UserRole.adviser):
        teacher = db.query(Teacher).filter(Teacher.user_id == target.id).first()
        if teacher is None:
            db.add(Teacher(user_id=target.id, department=data.department))
        else:
            teacher.department = data.department

    audit(
        db,
        uuid.UUID(actor_id),
        "user_updated",
        "user",
        target.id,
        f"role={target.role.value}; active={target.is_active}",
    )
    db.commit()
    db.refresh(target)
    return _serialize_user(target)


@router.post("/{user_id}/reset-password")
def admin_reset_password(
    user_id: uuid.UUID,
    data: AdminResetPasswordRequest,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    """Reset a user's password and require password change on next login."""
    target = db.query(User).filter(User.id == user_id).first()
    if target is None:
        raise HTTPException(status_code=404, detail="User account not found.")
    target.password_hash = hash_password(data.new_password)
    target.must_change_password = True
    audit(
        db,
        uuid.UUID(str(current_user["sub"])),
        "user_password_reset",
        "user",
        target.id,
        f"account_id={target.account_id}",
    )
    db.commit()
    return {"id": str(target.id), "message": "Password reset. User must change password on next login."}


@router.delete("/{user_id}")
def deactivate_user(
    user_id: uuid.UUID,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    """Soft-delete (deactivate) a user account."""
    target = db.query(User).filter(User.id == user_id).first()
    if target is None:
        raise HTTPException(status_code=404, detail="User account not found.")
    if str(target.id) == str(current_user["sub"]):
        raise HTTPException(status_code=409, detail="You cannot deactivate your own account.")
    target.is_active = False
    audit(
        db,
        uuid.UUID(str(current_user["sub"])),
        "user_deactivated",
        "user",
        target.id,
        f"account_id={target.account_id}",
    )
    db.commit()
    return {"id": str(target.id), "is_active": False}
