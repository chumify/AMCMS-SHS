"""Pydantic schemas for user CRUD operations."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr

from app.models.user import UserRole


class UserBase(BaseModel):
    """Common user fields shared across schemas."""

    email: EmailStr
    account_id: str
    first_name: str
    last_name: str
    honorific: str | None = None
    role: UserRole
    email_verified: bool = False
    must_change_password: bool = False


class UserCreate(UserBase):
    """Fields required when creating a new user."""

    password: str


class UserUpdate(BaseModel):
    """Optional fields for updating an existing user."""

    email: EmailStr | None = None
    account_id: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    role: UserRole | None = None
    is_active: bool | None = None


class EmailUpdateRequest(BaseModel):
    email: EmailStr


class UserResponse(UserBase):
    """User representation returned in API responses."""

    id: uuid.UUID
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
