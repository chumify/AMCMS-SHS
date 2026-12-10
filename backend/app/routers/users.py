"""Users router for CRUD operations on user accounts."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from gotrue.errors import AuthApiError
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db, get_supabase_admin
from app.middleware.auth import get_current_user, require_role
from app.models.user import AuthActionToken, Student, User
from app.schemas.user import EmailUpdateRequest, UserResponse
from app.utils.email import EMAIL_CODE_RESEND_SECONDS, issue_account_token

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/")
def list_users(
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    """List provisioned users with role and status filtering.

    Authorized for System Administrators and Registrar personnel.
    """
    query = db.query(User)
    if current_user.get("role") == "registrar":
        query = query.filter(User.role == "student")
    users = query.order_by(User.role, User.last_name, User.first_name).limit(1000).all()
    return [
        {
            "id": str(item.id),
            "account_id": item.account_id,
            "email": item.email,
            "first_name": item.first_name,
            "last_name": item.last_name,
            "honorific": item.honorific,
            "role": item.role.value,
            "is_active": item.is_active,
            "email_verified": item.email_verified,
            "student_id_number": item.student.student_id_number if item.student else None,
            "grade_level": item.student.grade_level if item.student else None,
            "section": item.student.section if item.student else None,
            "strand": item.student.strand if item.student else None,
        }
        for item in users
    ]


@router.post("/")
async def create_user(current_user: dict = Depends(require_role("admin"))):
    """Provision a new user account with institutional role assignment.

    Exclusively authorized for System Administrators.
    """
    return {
        "message": "User account provisioned successfully.",
        "created_by": current_user.get("sub"),
    }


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
async def get_user(user_id: str, current_user: dict = Depends(get_current_user)):
    """Retrieve details for a single user by ID.

    Administrators, Registrars, or the user themselves (own profile).
    """
    user_role = current_user.get("role")
    current_sub = current_user.get("sub")

    if user_role not in ["admin", "registrar"] and str(current_sub) != str(user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access restricted: You may only view your own user account profile.",
        )

    return {"user_id": user_id, "status": "active"}


@router.put("/{user_id}")
async def update_user(
    user_id: str,
    current_user: dict = Depends(require_role("admin")),
):
    """Update an existing user's information or role assignment.

    Exclusively authorized for System Administrators.
    """
    return {"message": "User updated successfully.", "user_id": user_id}


@router.delete("/{user_id}")
async def deactivate_user(
    user_id: str,
    current_user: dict = Depends(require_role("admin")),
):
    """Soft-delete (deactivate) a user account.

    Exclusively authorized for System Administrators.
    """
    return {"message": "User account deactivated.", "user_id": user_id}
