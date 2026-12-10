"""Authentication middleware and FastAPI dependencies."""

from __future__ import annotations

import uuid
from typing import Callable

import httpx
from fastapi import Depends, HTTPException, Request, status
from gotrue.errors import AuthApiError
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db, get_supabase
from app.models.user import User
from app.utils.jwt import verify_token

_bearer_scheme = HTTPBearer()


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    """FastAPI dependency that extracts and validates the JWT from the
    ``Authorization: Bearer <token>`` header.

    Returns:
        The decoded JWT payload as a dictionary.

    Raises:
        HTTPException: 401 if the token is missing, invalid, or expired.
    """
    token = credentials.credentials
    if settings.AUTH_PROVIDER == "supabase":
        try:
            auth_response = get_supabase().auth.get_user(token)
        except AuthApiError as exc:
            if exc.status in {400, 401, 403}:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired token",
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

        auth_user = auth_response.user if auth_response else None
        if auth_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        user = db.query(User).filter(User.auth_user_id == str(auth_user.id)).first()
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="This Supabase account is not linked to an AMCMS account.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        payload = {
            "sub": str(user.id),
            "auth_sub": str(auth_user.id),
            "email": user.email,
            "role": user.role.value,
        }
    else:
        try:
            payload = verify_token(token)
        except JWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

        if payload.get("sub") is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token missing subject claim",
                headers={"WWW-Authenticate": "Bearer"},
            )

        try:
            user_id = uuid.UUID(str(payload["sub"]))
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid user session",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

        user = db.query(User).filter(User.id == user_id).first()

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is unavailable",
            headers={"WWW-Authenticate": "Bearer"},
        )

    allowed_while_changing_password = {
        ("POST", "/api/auth/change-password"),
        ("POST", "/api/auth/logout"),
        ("POST", "/api/auth/email-verification/confirm"),
        ("GET", "/api/users/me"),
        ("PUT", "/api/users/me/email"),
    }
    if (
        user.must_change_password
        and (request.method, request.url.path) not in allowed_while_changing_password
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Change your default password before using the system.",
        )

    return payload


def require_role(*roles: str) -> Callable:
    """Dependency factory that checks whether the authenticated user has one
    of the specified roles.

    Args:
        roles: Allowed role names (e.g. ``"admin"``, ``"guidance"``).

    Returns:
        A FastAPI dependency function.
    """

    async def _role_checker(
        current_user: dict = Depends(get_current_user),
    ) -> dict:
        user_role = current_user.get("role", "")
        if user_role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user_role}' is not authorized. Required: {', '.join(roles)}",
            )
        return current_user

    return _role_checker
