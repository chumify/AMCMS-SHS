import httpx
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.models.user import AuthActionToken, Base, User, UserRole
from app.routers import auth
from app.schemas.auth import EmailCodeRequest
from app.utils.email import issue_account_token, send_account_email


def make_db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/email-otp-test.db")
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, expire_on_commit=False)()


def make_user(db):
    user = User(
        account_id="STU-OTP-001",
        email="student@example.com",
        password_hash="test-hash",
        role=UserRole.student,
        first_name="Test",
        last_name="Student",
    )
    db.add(user)
    db.commit()
    return user


def issue_email_code(db, user, monkeypatch):
    sent_messages = []
    monkeypatch.setattr("app.utils.email.send_account_email", lambda *args: sent_messages.append(args))
    code = issue_account_token(db, user, "email_verification")
    db.commit()
    assert sent_messages[0][2].find(code) >= 0
    return code


def test_resend_sends_to_any_recipient_domain(monkeypatch):
    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "resend")
    monkeypatch.setattr(settings, "RESEND_API_KEY", "re_test_key")
    monkeypatch.setattr(settings, "RESEND_FROM_EMAIL", "AMCMS <no-reply@example.com>")
    response = httpx.Response(
        200,
        request=httpx.Request("POST", "https://api.resend.com/emails"),
        json={"id": "email-id"},
    )
    requests = []

    def fake_post(url, **kwargs):
        requests.append((url, kwargs))
        return response

    monkeypatch.setattr("app.utils.email.httpx.post", fake_post)

    send_account_email(
        "student@outlook.com",
        "Verify your email",
        "Plain text body",
        "<p>HTML body</p>",
    )

    assert requests == [
        (
            "https://api.resend.com/emails",
            {
                "headers": {"Authorization": "Bearer re_test_key"},
                "json": {
                    "from": "AMCMS <no-reply@example.com>",
                    "to": ["student@outlook.com"],
                    "subject": "Verify your email",
                    "text": "Plain text body",
                    "html": "<p>HTML body</p>",
                },
                "timeout": 15,
            },
        )
    ]


def test_resend_requires_api_key_and_sender(monkeypatch):
    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "resend")
    monkeypatch.setattr(settings, "RESEND_API_KEY", "")
    monkeypatch.setattr(settings, "RESEND_FROM_EMAIL", "")

    with pytest.raises(HTTPException) as error:
        send_account_email("student@example.com", "Subject", "Text", "<p>HTML</p>")

    assert error.value.status_code == 503
    assert "Configure Resend" in error.value.detail


def test_resend_provider_error_returns_service_unavailable(monkeypatch):
    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "resend")
    monkeypatch.setattr(settings, "RESEND_API_KEY", "re_test_key")
    monkeypatch.setattr(settings, "RESEND_FROM_EMAIL", "AMCMS <no-reply@example.com>")
    response = httpx.Response(
        401,
        request=httpx.Request("POST", "https://api.resend.com/emails"),
        json={"message": "Unauthorized"},
    )

    def fake_post(url, **kwargs):
        return response

    monkeypatch.setattr("app.utils.email.httpx.post", fake_post)

    with pytest.raises(HTTPException) as error:
        send_account_email("student@example.com", "Subject", "Text", "<p>HTML</p>")

    assert error.value.status_code == 503
    assert "sender domain" in error.value.detail


def test_email_verification_code_is_six_digits_and_can_be_used_once(tmp_path, monkeypatch):
    db = make_db(tmp_path)
    user = make_user(db)
    monkeypatch.setattr(settings, "AUTH_PROVIDER", "local")
    code = issue_email_code(db, user, monkeypatch)

    assert len(code) == 6
    assert code.isdigit()
    response = auth.confirm_email_verification(
        EmailCodeRequest(code=code), {"sub": str(user.id)}, db
    )

    db.refresh(user)
    assert response["message"] == "Email verified successfully."
    assert user.email_verified is True
    assert db.query(AuthActionToken).one().used_at is not None
    with pytest.raises(HTTPException):
        auth.confirm_email_verification(
            EmailCodeRequest(code=code), {"sub": str(user.id)}, db
        )
    db.close()


def test_email_verification_code_locks_after_five_wrong_attempts(tmp_path, monkeypatch):
    db = make_db(tmp_path)
    user = make_user(db)
    monkeypatch.setattr(settings, "AUTH_PROVIDER", "local")
    code = issue_email_code(db, user, monkeypatch)
    wrong_code = "000000" if code != "000000" else "000001"

    for _ in range(5):
        with pytest.raises(HTTPException) as error:
            auth.confirm_email_verification(
                EmailCodeRequest(code=wrong_code), {"sub": str(user.id)}, db
            )
        assert error.value.status_code == 400

    token_record = db.query(AuthActionToken).one()
    assert token_record.attempt_count == 5
    assert token_record.used_at is not None
    assert user.email_verified is False
    db.close()