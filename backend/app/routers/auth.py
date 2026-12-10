"""Authentication router for login, logout, and token management."""

from __future__ import annotations

import hmac
import uuid
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from gotrue.errors import AuthApiError
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db, get_supabase, get_supabase_admin
from app.middleware.auth import get_current_user
from app.models.user import AuthActionToken, Student, User
from app.schemas.auth import (
    ChangePasswordRequest,
    EmailCodeRequest,
    EmailTokenRequest,
    GoogleOAuthExchangeRequest,
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    TokenResponse,
)
from app.schemas.user import UserResponse
from app.utils.email import (
    EMAIL_CODE_MAX_ATTEMPTS,
    _email_code_hash,
    find_valid_account_token,
    issue_account_token,
)
from app.utils.jwt import create_access_token, create_refresh_token, verify_token
from app.utils.security import hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])
_bearer_scheme = HTTPBearer()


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
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid student ID, account ID, or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if settings.AUTH_PROVIDER == "supabase":
        if not user.auth_user_id:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="This account is not linked to Supabase Auth. Run the account seed command.",
            )
        try:
            auth_response = get_supabase().auth.sign_in_with_password(
                {"email": user.email, "password": credentials.password}
            )
        except AuthApiError as exc:
            if exc.status in {400, 401}:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid student ID, account ID, or password.",
                    headers={"WWW-Authenticate": "Bearer"},
                ) from exc
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Supabase Auth is temporarily unavailable.",
            ) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Supabase Auth is temporarily unavailable.",
            ) from exc
        if (
            auth_response.session is None
            or auth_response.user is None
            or str(auth_response.user.id) != user.auth_user_id
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid student ID, account ID, or password.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return TokenResponse(
            access_token=auth_response.session.access_token,
            refresh_token=auth_response.session.refresh_token,
            token_type="bearer",
            user=UserResponse.model_validate(user),
        )

    if not verify_password(credentials.password, user.password_hash):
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


@router.post("/google", response_model=TokenResponse)
def exchange_google_token(
    credentials: GoogleOAuthExchangeRequest,
    db: Session = Depends(get_db),
):
    """Validate a Google Supabase identity and issue an AMCMS session."""
    if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured on the server.",
        )

    try:
        auth_response = get_supabase().auth.get_user(credentials.access_token)
    except AuthApiError as exc:
        if exc.status in {400, 401, 403}:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google sign-in session is invalid or expired.",
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Auth is temporarily unavailable.",
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Auth is temporarily unavailable.",
        ) from exc

    auth_user = auth_response.user if auth_response else None
    if auth_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google sign-in session is invalid or expired.",
        )

    app_metadata = auth_user.app_metadata or {}
    if app_metadata.get("provider") != "google":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sign in with a Google account to continue.",
        )
    if not auth_user.email or not auth_user.email_confirmed_at:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your Google account must have a verified email address.",
        )

    user = (
        db.query(User)
        .filter(func.lower(User.email) == auth_user.email.strip().lower())
        .with_for_update()
        .first()
    )
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active AMCMS account is linked to this Google email. Contact your school administrator.",
        )

    auth_user_id = str(auth_user.id)
    if user.auth_user_id and user.auth_user_id != auth_user_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This AMCMS account is linked to a different Google identity.",
        )

    user.auth_user_id = auth_user_id
    user.email_verified = True
    user.must_change_password = False
    db.commit()

    token_data = {"sub": str(user.id), "email": user.email, "role": user.role.value}
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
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

    if settings.AUTH_PROVIDER == "supabase":
        if not user.auth_user_id:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="This account is not linked to Supabase Auth.",
            )
        try:
            get_supabase_admin().auth.admin.update_user_by_id(
                user.auth_user_id,
                {"password": request.new_password},
            )
        except AuthApiError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to update the Supabase Auth password.",
            ) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Supabase Auth is temporarily unavailable.",
            ) from exc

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
    request: EmailCodeRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Verify the signed-in user's profile email using its one-time code."""
    user = db.query(User).filter(User.id == uuid.UUID(current_user["sub"])).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification code is invalid or expired. Request a new code from account settings.",
        )

    now = datetime.now(timezone.utc)
    token_record = (
        db.query(AuthActionToken)
        .filter(
            AuthActionToken.user_id == user.id,
            AuthActionToken.purpose == "email_verification",
            AuthActionToken.used_at.is_(None),
            AuthActionToken.expires_at > now,
        )
        .order_by(AuthActionToken.created_at.desc())
        .with_for_update()
        .first()
    )
    if token_record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification code is invalid or expired. Request a new code from account settings.",
        )

    if token_record.attempt_count >= EMAIL_CODE_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification code has expired after too many attempts. Request a new code.",
        )

    expected_hash = _email_code_hash(request.code, user.id)
    if not hmac.compare_digest(token_record.token_hash, expected_hash):
        token_record.attempt_count += 1
        if token_record.attempt_count >= EMAIL_CODE_MAX_ATTEMPTS:
            token_record.used_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The verification code is incorrect. Check the code and try again.",
        )

    if settings.AUTH_PROVIDER == "supabase":
        if not user.auth_user_id:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="This account is not linked to Supabase Auth.",
            )
        try:
            get_supabase_admin().auth.admin.update_user_by_id(
                user.auth_user_id,
                {"email": user.email, "email_confirm": True},
            )
        except AuthApiError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to verify the Supabase Auth email.",
            ) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Supabase Auth is temporarily unavailable.",
            ) from exc

    user.email_verified = True
    token_record.used_at = now
    db.commit()
    return {"message": "Email verified successfully."}


@router.post("/email-verification/confirm-link")
def confirm_email_verification_link(
    request: EmailTokenRequest,
    db: Session = Depends(get_db),
):
    """Accept previously issued verification links during the OTP transition."""
    token_record = find_valid_account_token(db, request.token, "email_verification")
    if token_record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This email verification link is invalid or expired. Request a new code from account settings.",
        )

    user = db.query(User).filter(User.id == token_record.user_id).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This email verification link is invalid or expired. Request a new code from account settings.",
        )

    if settings.AUTH_PROVIDER == "supabase":
        if not user.auth_user_id:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="This account is not linked to Supabase Auth.",
            )
        try:
            get_supabase_admin().auth.admin.update_user_by_id(
                user.auth_user_id,
                {"email": user.email, "email_confirm": True},
            )
        except AuthApiError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to verify the Supabase Auth email.",
            ) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Supabase Auth is temporarily unavailable.",
            ) from exc

    user.email_verified = True
    token_record.used_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Email verified successfully."}


@router.post("/logout")
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    current_user: dict = Depends(get_current_user),
):
    """Invalidate the current user's session."""
    if settings.AUTH_PROVIDER == "supabase":
        try:
            get_supabase_admin().auth.admin.sign_out(credentials.credentials)
        except AuthApiError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to close the Supabase session.",
            ) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Supabase Auth is temporarily unavailable.",
            ) from exc
    return {"message": "Session closed successfully."}


@router.post("/refresh")
async def refresh_token(token_str: str):
    """Exchange a valid refresh token for a new access token."""
    if settings.AUTH_PROVIDER == "supabase":
        try:
            response = get_supabase().auth.refresh_session(token_str)
        except AuthApiError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token is invalid or expired. Please sign in again.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Supabase Auth is temporarily unavailable.",
            ) from exc
        if response.session is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token is invalid or expired. Please sign in again.",
            )
        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "token_type": "bearer",
        }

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
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    if settings.AUTH_PROVIDER == "supabase":
        if not user.auth_user_id:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="This account is not linked to Supabase Auth.",
            )
        try:
            get_supabase().auth.sign_in_with_password(
                {"email": user.email, "password": data.current_password}
            )
            get_supabase_admin().auth.admin.update_user_by_id(
                user.auth_user_id,
                {"password": data.new_password},
            )
        except AuthApiError as exc:
            if exc.status in {400, 401}:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Current password is incorrect.",
                ) from exc
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to update the Supabase Auth password.",
            ) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Supabase Auth is temporarily unavailable.",
            ) from exc
    elif not verify_password(data.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    user.password_hash = hash_password(data.new_password)
    user.must_change_password = False
    db.commit()
    return {"message": "Password updated successfully."}
