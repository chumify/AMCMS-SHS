"""Pydantic schemas for authentication requests and responses."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field

from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    """Payload for user login using Account ID, Student ID / LRN, or Email."""

    identifier: str | None = Field(default=None, description="Account ID, Student LRN, or Email")
    email: str | None = Field(default=None, description="Alternative field for identifier")
    account_id: str | None = Field(default=None, description="Alternative field for identifier")
    password: str

    def get_login_identifier(self) -> str:
        """Resolve identifier from whichever field was provided."""
        val = self.identifier or self.account_id or self.email
        return val.strip() if val else ""


class GoogleOAuthExchangeRequest(BaseModel):
    access_token: str = Field(min_length=1)


class TokenResponse(BaseModel):
    """Response returned after successful authentication."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


class ChangePasswordRequest(BaseModel):
    """Payload for changing a user's password."""

    current_password: str
    new_password: str = Field(min_length=12, max_length=128)


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirmRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=12, max_length=128)


class EmailTokenRequest(BaseModel):
    token: str


class EmailCodeRequest(BaseModel):
    code: str = Field(pattern=r"^[0-9]{6}$")
