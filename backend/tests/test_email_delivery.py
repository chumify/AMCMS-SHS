import httpx
import pytest
from fastapi import HTTPException

from app.config import settings
from app.utils.email import send_account_email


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