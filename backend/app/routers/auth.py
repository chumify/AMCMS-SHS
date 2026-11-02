"""Authentication router for login, logout, and token management."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import AuthActionToken, Student, User
from app.schemas.auth import (
    ChangePasswordRequest,
    EmailTokenRequest,
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    TokenResponse,
)
from app.schemas.user import UserResponse
from app.utils.email import find_valid_account_token, issue_account_token
from app.utils.jwt import create_access_token, create_refresh_token, verify_token
from app.utils.security import hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(
    credentials: LoginRequest,
    db: Session = Depends(get_db),
):
    """Authenticate a user with a student ID or account ID and password.

    Email remains accepted as a backwards-compatible login identifier.
    """
    identifier = credentials.get_login_identifier()
    normalized_id = identifier.upper()
    user = (
        db.query(User)
        .outerjoin(Student, Student.user_id == User.id)
        .filter(
            or_(
                User.account_id == normalized_id,
                Student.student_id_number == identifier,
                User.email == identifier.lower(),
            )
        )
        .first()
    )
    if not user or not user.is_active or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid student ID, account ID, or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_data = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role.value,
    }
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post("/password-reset/request")
def request_password_reset(
    request: PasswordResetRequest,
    db: Session = Depends(get_db),
):
    """Email a reset link only to a matching, previously verified profile address."""
    user = (
        db.query(User)
        .filter(func.lower(User.email) == str(request.email).lower(), User.is_active.is_(True))
        .first()
    )
    if user and user.email_verified:
        issue_account_token(db, user, "password_reset")
        db.commit()

    return {
        "message": "If that verified email belongs to an active account, a password reset link will be sent."
    }


@router.post("/password-reset/confirm")
def confirm_password_reset(
    request: PasswordResetConfirmRequest,
    db: Session = Depends(get_db),
):
    """Consume a one-time email token and replace the account password."""
    token_record = find_valid_account_token(db, request.token, "password_reset")
    if token_record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link is invalid or expired. Request a new one.",
        )

    user = db.query(User).filter(User.id == token_record.user_id).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link is invalid or expired. Request a new one.",
        )

    user.password_hash = hash_password(request.new_password)
    user.must_change_password = False
    token_record.used_at = datetime.now(timezone.utc)
    db.query(AuthActionToken).filter(
        AuthActionToken.user_id == user.id,
        AuthActionToken.purpose == "password_reset",
        AuthActionToken.used_at.is_(None),
    ).update({"used_at": datetime.now(timezone.utc)}, synchronize_session=False)
    db.commit()
    return {"message": "Password reset successfully. You can now sign in."}


@router.post("/email-verification/confirm")
def confirm_email_verification(
    request: EmailTokenRequest,
    db: Session = Depends(get_db),
):
    """Verify the profile email using its single-use confirmation link."""
    token_record = find_valid_account_token(db, request.token, "email_verification")
    if token_record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This email verification link is invalid or expired. Request another from account settings.",
        )

    user = db.query(User).filter(User.id == token_record.user_id).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This email verification link is invalid or expired. Request another from account settings.",
        )

    user.email_verified = True
    token_record.used_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Email verified successfully."}


@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    """Invalidate the current user's session."""
    return {"message": "Session closed successfully."}


@router.post("/refresh")
async def refresh_token(token_str: str):
    """Exchange a valid refresh token for a new access token."""
    payload = verify_token(token_str)
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type.",
        )
    sub = payload.get("sub")
    role = payload.get("role")
    new_access = create_access_token({"sub": sub, "role": role})
    return {"access_token": new_access, "token_type": "bearer"}


@router.post("/change-password")
def change_password(
    data: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change the authenticated user's password."""
    user_id = current_user.get("sub")
    try:
        account_uuid = uuid.UUID(str(user_id))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user session.",
        ) from exc

    user = db.query(User).filter(User.id == account_uuid).first()
    if not user or not verify_password(data.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    user.password_hash = hash_password(data.new_password)
    user.must_change_password = False
    db.commit()
    return {"message": "Password updated successfully."}
