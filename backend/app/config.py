"""Application configuration loaded from environment variables."""

from __future__ import annotations

from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings populated from the .env file."""

    # Supabase services are optional for local development.
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_SERVICE_KEY: str = ""
    SUPABASE_STORAGE_BUCKET: str = "private-documents"
    AUTH_PROVIDER: Literal["local", "supabase"] = "local"
    DOCUMENT_STORAGE_BACKEND: Literal["local", "supabase"] = "local"
    DATABASE_URL: str = "sqlite:///./amcms.db"

    # JWT
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Application
    APP_NAME: str = "AMCMS"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"
    APP_BASE_URL: str = "http://localhost:5173"

    # SMTP email delivery (required for email verification and password recovery)
    EMAIL_PROVIDER: Literal["smtp", "resend"] = "smtp"
    RESEND_API_KEY: str = ""
    RESEND_FROM_EMAIL: str = ""
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False

    # QR Code
    QR_CODE_EXPIRY_MINUTES: int = 10
    LATE_THRESHOLD_MINUTES: int = 10

    @property
    def cors_origins_list(self) -> list[str]:
        """Return CORS origins as a list of strings."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    @model_validator(mode="after")
    def validate_supabase_settings(self) -> "Settings":
        if self.AUTH_PROVIDER == "supabase" or self.DOCUMENT_STORAGE_BACKEND == "supabase":
            missing = [
                name
                for name, value in (
                    ("SUPABASE_URL", self.SUPABASE_URL),
                    ("SUPABASE_KEY", self.SUPABASE_KEY),
                    ("SUPABASE_SERVICE_KEY", self.SUPABASE_SERVICE_KEY),
                )
                if not value
            ]
            if missing:
                raise ValueError(
                    "Supabase mode requires configured values for: " + ", ".join(missing)
                )
        return self

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


settings = Settings()
