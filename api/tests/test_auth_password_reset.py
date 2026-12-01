"""UC-USR-03 Reset Password (SD2): main scenario and alternates 2a, 4a, 4b."""

from __future__ import annotations

from datetime import timedelta

from tests.auth_support import NEW_PASSWORD, STRONG_PASSWORD, AuthEnv, assert_error

REQUEST = "/api/v1/auth/password-reset/request"
CONFIRM = "/api/v1/auth/password-reset/confirm"


def test_request_for_registered_email_sends_a_30_minute_link(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    response = auth_env.client.post(REQUEST, json={"email": "Amna@example.com"})
    assert response.status_code == 202
    assert response.json() == {}
    [token] = auth_env.tokens("password_reset")
    assert token.expires_at - token.created_at == timedelta(minutes=30)
    _kind, to, link = auth_env.email.sent[-1]
    assert to == "amna@example.com"
    assert link.startswith("http://localhost:5173/reset-password?token=")


def test_request_for_unknown_email_gives_the_same_reply_2a(auth_env: AuthEnv) -> None:
    before = len(auth_env.email.sent)
    response = auth_env.client.post(REQUEST, json={"email": "ghost@example.com"})
    assert response.status_code == 202
    assert response.json() == {}
    assert len(auth_env.email.sent) == before
    assert auth_env.tokens("password_reset") == []


def test_confirm_sets_new_password_revokes_sessions_and_clears_lockout(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    assert auth_env.login().status_code == 200
    for _ in range(5):
        auth_env.login(password="wrong password 1")
    assert auth_env.user().account_status == "locked"

    auth_env.client.post(REQUEST, json={"email": "amna@example.com"})
    token = auth_env.last_link_token("password reset")
    response = auth_env.client.post(CONFIRM, json={"token": token, "new_password": NEW_PASSWORD})
    assert response.status_code == 204

    user = auth_env.user()
    assert user.account_status == "active"
    assert user.failed_login_count == 0
    assert user.locked_until is None
    assert all(t.used_at is not None for t in auth_env.tokens("refresh"))
    assert all(t.used_at is not None for t in auth_env.tokens("password_reset"))
    assert "auth.password_reset" in auth_env.audit_actions()
    # The old refresh token no longer works; the old password fails; the new one works.
    assert_error(auth_env.client.post("/api/v1/auth/refresh"), 401, "SESSION_EXPIRED")
    assert_error(auth_env.login(password=STRONG_PASSWORD), 401, "INVALID_CREDENTIALS")
    assert auth_env.login(password=NEW_PASSWORD).status_code == 200


def test_reset_token_cannot_be_reused_4a(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    auth_env.client.post(REQUEST, json={"email": "amna@example.com"})
    token = auth_env.last_link_token("password reset")
    auth_env.client.post(CONFIRM, json={"token": token, "new_password": NEW_PASSWORD})
    response = auth_env.client.post(
        CONFIRM, json={"token": token, "new_password": "another pass 99"}
    )
    assert_error(response, 400, "TOKEN_INVALID")


def test_reset_token_expires_after_30_minutes_4a(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    auth_env.client.post(REQUEST, json={"email": "amna@example.com"})
    token = auth_env.last_link_token("password reset")
    auth_env.clock.advance(timedelta(minutes=30))
    response = auth_env.client.post(CONFIRM, json={"token": token, "new_password": NEW_PASSWORD})
    assert_error(response, 400, "TOKEN_INVALID")
    assert auth_env.login(password=STRONG_PASSWORD).status_code == 200


def test_invalid_reset_token_4a(auth_env: AuthEnv) -> None:
    response = auth_env.client.post(
        CONFIRM, json={"token": "made-up", "new_password": NEW_PASSWORD}
    )
    assert_error(response, 400, "TOKEN_INVALID")


def test_new_password_must_meet_the_policy_4b(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    auth_env.client.post(REQUEST, json={"email": "amna@example.com"})
    token = auth_env.last_link_token("password reset")
    response = auth_env.client.post(CONFIRM, json={"token": token, "new_password": "short"})
    body = assert_error(response, 422, "VALIDATION_ERROR")
    assert body["details"][0]["loc"] == ["body", "new_password"]  # type: ignore[index]
    # The token is still usable after a rejected attempt.
    ok = auth_env.client.post(CONFIRM, json={"token": token, "new_password": NEW_PASSWORD})
    assert ok.status_code == 204
