from datetime import datetime, timezone
from types import SimpleNamespace
import uuid

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.models.user import Base, Student, User, UserRole
from app.routers import auth
from app.schemas.auth import GoogleOAuthExchangeRequest
from app.utils.jwt import verify_token


def make_db(tmp_path):
	engine = create_engine(f"sqlite:///{tmp_path}/google-oauth-test.db")
	Base.metadata.create_all(bind=engine)
	return sessionmaker(bind=engine, expire_on_commit=False)()


def make_supabase_user(provider="google", confirmed=True):
	return SimpleNamespace(
		id=uuid.uuid4(),
		email="student@example.com",
		email_confirmed_at=datetime.now(timezone.utc) if confirmed else None,
		app_metadata={"provider": provider},
	)


def test_google_exchange_links_existing_account_and_issues_amcms_tokens(tmp_path, monkeypatch):
	db = make_db(tmp_path)
	user = User(
		account_id="STU-001",
		email="student@example.com",
		password_hash="random-password-hash",
		role=UserRole.student,
		first_name="Rovic",
		last_name="De Guia",
		must_change_password=True,
	)
	db.add(user)
	db.commit()
	auth_user = make_supabase_user()
	monkeypatch.setattr(settings, "SUPABASE_URL", "https://project.supabase.co")
	monkeypatch.setattr(settings, "SUPABASE_KEY", "sb_publishable_test")
	monkeypatch.setattr(
		auth,
		"get_supabase",
		lambda: SimpleNamespace(auth=SimpleNamespace(get_user=lambda token: SimpleNamespace(user=auth_user))),
	)

	response = auth.exchange_google_token(
		GoogleOAuthExchangeRequest(access_token="supabase-access-token"), db
	)

	db.refresh(user)
	assert user.auth_user_id == str(auth_user.id)
	assert user.email_verified is True
	assert user.must_change_password is False
	assert verify_token(response.access_token)["sub"] == str(user.id)
	assert response.user.role == UserRole.student
	db.close()


@pytest.mark.parametrize(
	("provider", "confirmed", "expected_status"),
	[("email", True, 403), ("google", False, 403)],
)
def test_google_exchange_rejects_non_google_or_unverified_identity(
	tmp_path, monkeypatch, provider, confirmed, expected_status
):
	db = make_db(tmp_path)
	user = make_supabase_user(provider=provider, confirmed=confirmed)
	monkeypatch.setattr(settings, "SUPABASE_URL", "https://project.supabase.co")
	monkeypatch.setattr(settings, "SUPABASE_KEY", "sb_publishable_test")
	monkeypatch.setattr(
		auth,
		"get_supabase",
		lambda: SimpleNamespace(auth=SimpleNamespace(get_user=lambda token: SimpleNamespace(user=user))),
	)

	with pytest.raises(HTTPException) as error:
		auth.exchange_google_token(GoogleOAuthExchangeRequest(access_token="token"), db)

	assert error.value.status_code == expected_status
	db.close()


def test_google_exchange_does_not_provision_unknown_email(tmp_path, monkeypatch):
	db = make_db(tmp_path)
	user = make_supabase_user()
	monkeypatch.setattr(settings, "SUPABASE_URL", "https://project.supabase.co")
	monkeypatch.setattr(settings, "SUPABASE_KEY", "sb_publishable_test")
	monkeypatch.setattr(
		auth,
		"get_supabase",
		lambda: SimpleNamespace(auth=SimpleNamespace(get_user=lambda token: SimpleNamespace(user=user))),
	)

	with pytest.raises(HTTPException) as error:
		auth.exchange_google_token(GoogleOAuthExchangeRequest(access_token="token"), db)

	assert error.value.status_code == 403
	assert db.query(User).count() == 0
	db.close()