from datetime import datetime, timedelta, timezone
import logging

import pytest

from app.core import security_policy as policy
from app.db.models.account_verification import AccountVerification
from app.db.models.user import User
from app.core.config import settings
from app.schemas import user as user_schema
from app.schemas.validators import normalize_email_address
from app.services.auth import account_verification as verification
from app.services.messaging import email as email_service
from .conftest import login, sent_verification_codes


REQUEST = "/api/v1/auth/me/email-verification/request"
CONFIRM = "/api/v1/auth/me/email-verification/confirm"


@pytest.fixture
def verification_clock(monkeypatch):
    clock = {"now": datetime.now(timezone.utc).replace(microsecond=0)}
    codes = iter(("123456", "654321", "246810"))
    monkeypatch.setattr(verification, "_now", lambda: clock["now"])
    monkeypatch.setattr(verification, "_generate_code", lambda: next(codes))
    monkeypatch.setattr(policy, "ALLOW_LOG_VERIFICATION_CODES", False)
    return clock


@pytest.fixture
def pending_account(client, db, user_factory, verification_clock):
    user = user_factory(email="resend.pending@gmail.com", email_verified=False)
    db.commit()
    login(client, user.email)
    return user, verification_clock


def code_rows(db, user):
    return db.query(AccountVerification).filter_by(
        user_id=user.id, purpose=verification.PURPOSE_EMAIL_VERIFICATION,
    ).order_by(AccountVerification.id).populate_existing().all()


def assert_no_code(response, *codes):
    assert not {"code", "code_hash", "verification_code"}.intersection(response.json())
    for code in codes:
        assert code not in response.text
        assert code not in str(dict(response.headers))


def test_resend_requires_authentication(client, db):
    response = client.post(REQUEST)
    assert response.status_code == 401
    assert db.query(AccountVerification).count() == 0
    assert sent_verification_codes == []


@pytest.mark.parametrize("guard,status", [
    ("missing-csrf", 403), ("wrong-csrf", 403), ("inactive", 401), ("revoked-session", 401),
])
def test_resend_enforces_session_and_csrf(client, db, pending_account, guard, status):
    user, _ = pending_account
    if guard == "missing-csrf":
        client.headers.pop(policy.CSRF_HEADER_NAME)
    elif guard == "wrong-csrf":
        client.headers[policy.CSRF_HEADER_NAME] = "not-the-session-token"
    elif guard == "inactive":
        user.is_active = False
    else:
        user.session_version += 1
    db.commit()
    response = client.post(REQUEST)
    assert response.status_code == status, response.text
    assert code_rows(db, user) == []
    assert sent_verification_codes == []


def test_unverified_user_can_request_code_without_exposing_it(client, db, pending_account, caplog):
    user, _ = pending_account
    response = client.post(REQUEST)
    assert response.status_code == 200, response.text
    assert response.json() == {
        "status": "verification_required", "delivery": "email",
        "expires_in_minutes": 15, "resend_after_seconds": 300,
        "message": "C\u00f3digo enviado para o email informado.",
    }
    assert sent_verification_codes == [(user.email, "123456")]
    assert_no_code(response, "123456")
    assert "123456" not in caplog.text
    stored = code_rows(db, user)[0]
    assert stored.target_value == user.email and stored.used_at is None
    assert stored.code_hash == verification._hash_code("123456")
    assert stored.code_hash != "123456"
    db.expire_all()
    assert db.get(User, user.id).email_verified is False


def test_resend_cooldown_reports_300_seconds_and_allows_boundary(client, db, pending_account):
    user, clock = pending_account
    assert client.post(REQUEST).status_code == 200
    first = code_rows(db, user)[0]
    # Match the DB server timestamp to the simulated service clock.
    first.created_at = clock["now"]
    db.commit()
    blocked = client.post(REQUEST)
    assert blocked.status_code == 429 and blocked.headers["Retry-After"] == "300"
    assert_no_code(blocked, "123456")
    assert len(code_rows(db, user)) == 1 and len(sent_verification_codes) == 1
    clock["now"] += timedelta(seconds=299)
    blocked = client.post(REQUEST)
    assert blocked.status_code == 429 and blocked.headers["Retry-After"] == "1"
    clock["now"] += timedelta(seconds=1)
    resent = client.post(REQUEST)
    assert resent.status_code == 200, resent.text
    assert_no_code(resent, "123456", "654321")
    old, new = code_rows(db, user)
    assert old.used_at is not None and new.used_at is None
    assert new.code_hash != old.code_hash
    assert sent_verification_codes == [(user.email, "123456"), (user.email, "654321")]


@pytest.mark.parametrize("elapsed_seconds", [300, 900, 901])
def test_resend_invalidates_old_code_and_accepts_new_after_expiry(
    client, db, pending_account, elapsed_seconds,
):
    user, clock = pending_account
    assert client.post(REQUEST).status_code == 200
    first = code_rows(db, user)[0]
    first.created_at = clock["now"]
    db.commit()
    clock["now"] += timedelta(seconds=elapsed_seconds)
    if elapsed_seconds >= 900:
        expired = client.post(CONFIRM, json={"code": "123456"})
        assert expired.status_code == 400
        assert_no_code(expired, "123456")
    resent = client.post(REQUEST)
    assert resent.status_code == 200, resent.text
    assert_no_code(resent, "123456", "654321")
    old, new = code_rows(db, user)
    assert old.used_at is not None and new.used_at is None
    assert old.code_hash != new.code_hash
    rejected = client.post(CONFIRM, json={"code": "123456"})
    assert rejected.status_code == 400
    assert_no_code(rejected, "123456", "654321")
    accepted = client.post(CONFIRM, json={"code": "654321"})
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["email_verified"] is True
    assert_no_code(accepted, "123456", "654321")
    db.expire_all()
    stored = db.get(User, user.id)
    assert stored.email_verified is True and stored.email_verified_at is not None
    assert all(row.used_at is not None for row in code_rows(db, user))


def test_verified_user_is_idempotent_and_receives_no_new_code(client, db, pending_account):
    user, _ = pending_account
    user.email_verified = True
    db.commit()
    for _ in range(2):
        response = client.post(REQUEST)
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "message": "Email j\u00e1 confirmado."}
    assert code_rows(db, user) == []
    assert sent_verification_codes == []


def test_registered_account_can_resend_expired_signup_code(
    client, db, verification_clock, monkeypatch,
):
    # Exercise registration without depending on an external DNS resolver.
    monkeypatch.setattr(user_schema, "normalize_email_address", lambda value, **_: (
        normalize_email_address(value, check_deliverability=False)
    ))
    email = "resend.registered@gmail.com"
    registered = client.post("/api/v1/users/", json={
        "name": "Pessoa Teste", "email": email, "password": "SenhaTeste123",
    })
    assert registered.status_code == 201, registered.text
    assert registered.json()["email_verified"] is False
    assert_no_code(registered, "123456")
    user = db.get(User, registered.json()["id"])
    assert len(code_rows(db, user)) == 1
    login(client, email)
    assert client.get("/api/v1/tickets/").status_code == 403
    verification_clock["now"] += timedelta(minutes=15)
    resent = client.post(REQUEST)
    assert resent.status_code == 200, resent.text
    assert sent_verification_codes == [(email, "123456"), (email, "654321")]
    assert_no_code(resent, "123456", "654321")
    assert client.post(CONFIRM, json={"code": "123456"}).status_code == 400
    confirmed = client.post(CONFIRM, json={"code": "654321"})
    assert confirmed.status_code == 200 and confirmed.json()["email_verified"] is True
    assert client.get("/api/v1/tickets/").status_code == 200


@pytest.mark.parametrize("log_codes,delivery", [(False, "unavailable"), (True, "log")])
def test_failed_delivery_does_not_claim_a_hidden_log_code(
    client, db, pending_account, monkeypatch, caplog, log_codes, delivery,
):
    user, _ = pending_account
    # Alembic's fileConfig may disable existing loggers in earlier tests.
    monkeypatch.setattr(verification.logger, "disabled", False)
    monkeypatch.setattr(verification.logger, "propagate", True)
    caplog.set_level(logging.WARNING, logger=verification.logger.name)
    monkeypatch.setattr(policy, "ALLOW_LOG_VERIFICATION_CODES", log_codes)
    monkeypatch.setattr(settings, "SMTP_USERNAME", "")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "")
    monkeypatch.setattr(verification, "send_email", email_service.send_email)
    response = client.post(REQUEST)
    assert response.status_code == 200
    assert response.json()["status"] == "verification_required"
    assert response.json()["delivery"] == delivery
    assert response.json()["resend_after_seconds"] == 300
    assert response.json()["expires_in_minutes"] == 15
    assert_no_code(response, "123456")
    assert ("123456" in caplog.text) is log_codes
    if not log_codes:
        assert "logs" not in response.json()["message"]
    assert len(code_rows(db, user)) == 1
