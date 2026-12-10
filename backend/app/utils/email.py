"""SMTP email delivery and single-use account action links."""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.models.user import AuthActionToken, User

logger = logging.getLogger(__name__)

TOKEN_LIFETIMES = {
    "email_verification": timedelta(minutes=10),
    "password_reset": timedelta(minutes=30),
}
EMAIL_CODE_MAX_ATTEMPTS = 5
EMAIL_CODE_RESEND_SECONDS = 60


def send_account_email(recipient: str, subject: str, text_body: str, html_body: str) -> None:
    """Deliver an account email or raise a clear service error."""
    if settings.EMAIL_PROVIDER == "resend":
        _send_resend_email(recipient, subject, text_body, html_body)
        return

    if not settings.SMTP_HOST or not settings.SMTP_FROM_EMAIL:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email delivery is not configured. Configure SMTP to continue.",
        )

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.SMTP_FROM_EMAIL
    message["To"] = recipient
    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")

    try:
        if settings.SMTP_USE_SSL:
            with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as smtp:
                _send_smtp_message(smtp, message)
        else:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as smtp:
                if settings.SMTP_USE_TLS:
                    smtp.starttls()
                _send_smtp_message(smtp, message)
    except (OSError, smtplib.SMTPException) as exc:
        logger.exception("Could not deliver account email")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not deliver email. Check the SMTP configuration and try again.",
        ) from exc


def _send_resend_email(recipient: str, subject: str, text_body: str, html_body: str) -> None:
    if not settings.RESEND_API_KEY or not settings.RESEND_FROM_EMAIL:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email delivery is not configured. Configure Resend to continue.",
        )

    try:
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
            json={
                "from": settings.RESEND_FROM_EMAIL,
                "to": [recipient],
                "subject": subject,
                "text": text_body,
                "html": html_body,
            },
            timeout=15,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        logger.warning("Resend email delivery returned HTTP %s", exc.response.status_code)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not deliver email. Check the Resend API key and sender domain.",
        ) from exc
    except httpx.RequestError as exc:
        logger.warning("Resend email delivery failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not reach the email provider. Try again later.",
        ) from exc


def _send_smtp_message(smtp: smtplib.SMTP, message: EmailMessage) -> None:
    if settings.SMTP_USERNAME:
        smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
    smtp.send_message(message)


def issue_account_token(
    db: Session,
    user: User,
    purpose: str,
) -> str:
    """Store a hash of a one-time email code or password-reset token and deliver it."""
    lifetime = TOKEN_LIFETIMES[purpose]
    if purpose == "email_verification":
        raw_token = f"{secrets.randbelow(1_000_000):06d}"
        token_hash = _email_code_hash(raw_token, user.id)
    else:
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    expires_at = datetime.now(timezone.utc) + lifetime

    db.query(AuthActionToken).filter(
        AuthActionToken.user_id == user.id,
        AuthActionToken.purpose == purpose,
        AuthActionToken.used_at.is_(None),
    ).update({"used_at": datetime.now(timezone.utc)}, synchronize_session=False)
    db.add(
        AuthActionToken(
            user_id=user.id,
            token_hash=token_hash,
            purpose=purpose,
            expires_at=expires_at,
        )
    )
    db.flush()

    if purpose == "email_verification":
        send_account_email(
            user.email,
            "AMCMS email verification code",
            f"Your AMCMS verification code is {raw_token}. It expires in 10 minutes. "
            "If you did not request this, you can ignore this message.",
            (
                "<p>Your AMCMS email verification code is:</p>"
                f"<p style=\"font-size:24px;font-weight:bold;letter-spacing:4px\">{raw_token}</p>"
                "<p>This code expires in 10 minutes. If you did not request this, "
                "you can ignore this message.</p>"
            ),
        )
    else:
        link = f"{settings.APP_BASE_URL.rstrip('/')}/forgot-password?{urlencode({'token': raw_token})}"
        send_account_email(
            user.email,
            "AMCMS password reset",
            f"Use this link to reset your password: {link}\n\nThis link expires in {lifetime}. "
            "If you did not request this, you can ignore this message.",
            (
                "<p>Use this link to reset your password:</p>"
                f'<p><a href="{link}">{link}</a></p>'
                f"<p>This link expires in {lifetime}. If you did not request this, "
                "you can ignore this message.</p>"
            ),
        )
    return raw_token


def find_valid_account_token(db: Session, raw_token: str, purpose: str) -> AuthActionToken | None:
    """Return a matching, unused, unexpired token without storing raw secrets."""
    digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    token_record = (
        db.query(AuthActionToken)
        .filter(
            AuthActionToken.token_hash == digest,
            AuthActionToken.purpose == purpose,
            AuthActionToken.used_at.is_(None),
            AuthActionToken.expires_at > datetime.now(timezone.utc),
        )
        .first()
    )
    return token_record


def _email_code_hash(code: str, user_id: object) -> str:
    message = f"email_verification:{user_id}:{code}".encode("utf-8")
    return hmac.new(settings.JWT_SECRET_KEY.encode("utf-8"), message, hashlib.sha256).hexdigest()
