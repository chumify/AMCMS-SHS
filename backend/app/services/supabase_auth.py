"""Server-only helpers for linking AMCMS users to Supabase Auth identities."""

from __future__ import annotations

from typing import Any

import httpx
from gotrue.errors import AuthApiError
from gotrue.types import User as SupabaseUser

from app.database import get_supabase_admin


class SupabaseAuthServiceError(RuntimeError):
    """Raised when a Supabase Auth administration operation fails."""


def _find_user_by_email(email: str) -> SupabaseUser | None:
    admin = get_supabase_admin().auth.admin
    page = 1
    page_size = 1000
    while True:
        users = admin.list_users(page=page, per_page=page_size)
        match = next(
            (user for user in users if user.email and user.email.lower() == email.lower()),
            None,
        )
        if match is not None:
            return match
        if len(users) < page_size:
            return None
        page += 1


def ensure_supabase_auth_user(
    email: str,
    password: str,
    account_id: str,
) -> str:
    """Find or create a confirmed demo Auth user and return its Auth UUID."""
    existing = _find_user_by_email(email)
    if existing is not None:
        return str(existing.id)

    try:
        response = get_supabase_admin().auth.admin.create_user(
            {
                "email": email,
                "password": password,
                "email_confirm": True,
                "user_metadata": {"account_id": account_id},
            }
        )
    except (AuthApiError, httpx.HTTPError) as exc:
        raise SupabaseAuthServiceError(
            f"Unable to provision Supabase Auth identity for {account_id}."
        ) from exc
    if response.user is None:
        raise SupabaseAuthServiceError(
            f"Supabase Auth returned no identity for {account_id}."
        )
    return str(response.user.id)


def update_supabase_auth_user(auth_user_id: str, attributes: dict[str, Any]) -> None:
    """Update an Auth identity through the server-only admin API."""
    try:
        get_supabase_admin().auth.admin.update_user_by_id(auth_user_id, attributes)
    except (AuthApiError, httpx.HTTPError) as exc:
        raise SupabaseAuthServiceError(
            "Unable to update the Supabase Auth identity."
        ) from exc
