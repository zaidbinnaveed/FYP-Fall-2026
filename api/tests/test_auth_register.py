"""UC-USR-01 Register Account (SD1 msgs 2-27, ST1): main scenario and alternates 3a, 5a."""

from __future__ import annotations

from datetime import timedelta

import pytest

from tests.auth_support import STRONG_PASSWORD, AuthEnv, assert_error

PROFESSIONAL_PROFILE = {
    "designation": "Consultant",
    "specialty": "pathologist",
    "institution": "Example Teaching Hospital",
}


def test_register_patient_creates_pending_account_and_sends_link(auth_env: AuthEnv) -> None:
    body = auth_env.register("Amna@Example.com", phone="+920000000000")
    assert body["account_status"] == "pending_verification"
    assert set(body) == {"user_id", "account_status"}
    user = auth_env.user("amna@example.com")  # stored lower-case
    assert user.password_hash.startswith("$argon2id$")
    assert STRONG_PASSWORD not in user.password_hash
    assert user.failed_login_count == 0
    [token] = auth_env.tokens("email_verification")
    assert token.expires_at - token.created_at == timedelta(hours=24)
    assert len(token.token_hash) == 64
    assert auth_env.last_link_token("email verification")
    assert "auth.register" in auth_env.audit_actions()


def test_register_link_points_at_the_spa(auth_env: AuthEnv) -> None:
    auth_env.register()
    _kind, to, link = auth_env.email.sent[-1]
    assert to == "amna@example.com"
    assert link.startswith("http://localhost:5173/verify-email?token=")


def test_register_duplicate_email_is_rejected_3a(auth_env: AuthEnv) -> None:
    auth_env.register()
    response = auth_env.client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Someone Else",
            "email": "AMNA@example.com",
            "password": STRONG_PASSWORD,
            "role": "patient",
            "profile": {},
        },
    )
    body = assert_error(response, 409, "EMAIL_EXISTS")
    assert body["message"] == "An account with this email already exists"


@pytest.mark.parametrize(
    ("password", "reason"),
    [
        ("short1a", "at least 10"),
        ("onlyletterspassword", "letters and digits"),
        ("12345678901234", "letters and digits"),
        ("a1" * 65, "at most 128"),
    ],
)
def test_register_weak_password_is_rejected(auth_env: AuthEnv, password: str, reason: str) -> None:
    response = auth_env.client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Amna Khan",
            "email": "amna@example.com",
            "password": password,
            "role": "patient",
        },
    )
    body = assert_error(response, 422, "VALIDATION_ERROR")
    details = body["details"]
    assert isinstance(details, list)
    assert details[0]["loc"] == ["body", "password"]
    assert reason in details[0]["msg"]
    assert auth_env.tokens("email_verification") == []


@pytest.mark.parametrize("email", ["not-an-email", "a@b", "two@@example.com", "sp ace@example.com"])
def test_register_invalid_email_is_rejected(auth_env: AuthEnv, email: str) -> None:
    response = auth_env.client.post(
        "/api/v1/auth/register",
        json={"full_name": "A", "email": email, "password": STRONG_PASSWORD, "role": "patient"},
    )
    assert_error(response, 422, "VALIDATION_ERROR")


def test_register_admin_role_is_not_self_service(auth_env: AuthEnv) -> None:
    response = auth_env.client.post(
        "/api/v1/auth/register",
        json={"full_name": "A", "email": "a@x.org", "password": STRONG_PASSWORD, "role": "admin"},
    )
    assert_error(response, 422, "VALIDATION_ERROR")


def test_register_professional_requires_profile_fields(auth_env: AuthEnv) -> None:
    response = auth_env.client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Dr Bilal",
            "email": "bilal@example.com",
            "password": STRONG_PASSWORD,
            "role": "professional",
            "profile": {"designation": "Consultant", "specialty": "astrologer"},
        },
    )
    body = assert_error(response, 422, "VALIDATION_ERROR")
    locs = [tuple(d["loc"]) for d in body["details"]]  # type: ignore[union-attr]
    assert ("body", "profile", "specialty") in locs
    assert ("body", "profile", "institution") in locs


def test_verify_email_activates_a_patient(auth_env: AuthEnv) -> None:
    auth_env.register()
    token = auth_env.last_link_token("email verification")
    response = auth_env.client.post("/api/v1/auth/verify-email", json={"token": token})
    assert response.status_code == 200
    assert response.json() == {"account_status": "active"}
    assert auth_env.user().account_status == "active"
    assert "auth.verify_email" in auth_env.audit_actions()


def test_verify_email_moves_a_professional_to_pending_approval(auth_env: AuthEnv) -> None:
    auth_env.register("bilal@example.com", role="professional", profile=PROFESSIONAL_PROFILE)
    token = auth_env.last_link_token("email verification")
    response = auth_env.client.post("/api/v1/auth/verify-email", json={"token": token})
    assert response.json() == {"account_status": "pending_approval"}


def test_verify_email_token_already_used_5a(auth_env: AuthEnv) -> None:
    auth_env.register()
    token = auth_env.last_link_token("email verification")
    auth_env.client.post("/api/v1/auth/verify-email", json={"token": token})
    response = auth_env.client.post("/api/v1/auth/verify-email", json={"token": token})
    assert_error(response, 400, "TOKEN_INVALID")


def test_verify_email_token_expired_5a(auth_env: AuthEnv) -> None:
    auth_env.register()
    token = auth_env.last_link_token("email verification")
    auth_env.clock.advance(timedelta(hours=24, seconds=1))
    response = auth_env.client.post("/api/v1/auth/verify-email", json={"token": token})
    assert_error(response, 400, "TOKEN_INVALID")
    assert auth_env.user().account_status == "pending_verification"


def test_verify_email_unknown_token(auth_env: AuthEnv) -> None:
    response = auth_env.client.post("/api/v1/auth/verify-email", json={"token": "nope"})
    assert_error(response, 400, "TOKEN_INVALID")


def test_resend_verification_issues_a_new_working_link_5a(auth_env: AuthEnv) -> None:
    auth_env.register()
    auth_env.clock.advance(timedelta(hours=25))
    response = auth_env.client.post(
        "/api/v1/auth/verify-email/resend", json={"email": "amna@example.com"}
    )
    assert response.status_code == 202
    assert response.json() == {}
    token = auth_env.last_link_token("email verification")
    ok = auth_env.client.post("/api/v1/auth/verify-email", json={"token": token})
    assert ok.json() == {"account_status": "active"}


def test_resend_verification_is_generic_for_unknown_or_verified(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    before = len(auth_env.email.sent)
    for email in ("amna@example.com", "nobody@example.com"):
        response = auth_env.client.post("/api/v1/auth/verify-email/resend", json={"email": email})
        assert response.status_code == 202
        assert response.json() == {}
    assert len(auth_env.email.sent) == before
