"""UC-USR-02 Log In / Log Out (SD1 msgs 38-74, ST1 lockout): main scenario and 2a, 2b, 2c, 5a."""

from __future__ import annotations

from datetime import timedelta

import httpx

from tests.auth_support import STRONG_PASSWORD, AuthEnv, assert_error

PROFESSIONAL_PROFILE = {
    "designation": "Consultant",
    "specialty": "oncologist",
    "institution": "Example Teaching Hospital",
}


def _set_cookies(response: httpx.Response) -> dict[str, str]:
    """Set-Cookie headers keyed by cookie name (lower-cased header text)."""
    out: dict[str, str] = {}
    for header in response.headers.get_list("set-cookie"):
        name = header.split("=", 1)[0]
        out[name] = header.lower()
    return out


def test_login_success_sets_httponly_cookies(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    response = auth_env.login()
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"user_id", "role", "full_name"}
    assert body["role"] == "patient"
    assert body["full_name"] == "Amna Khan"
    cookies = _set_cookies(response)
    access, refresh = cookies["access_token"], cookies["refresh_token"]
    for header in (access, refresh):
        assert "httponly" in header
        assert "samesite=lax" in header
        assert "secure" in header
    assert "max-age=900" in access
    assert "path=/;" in access or access.endswith("path=/")
    assert f"max-age={7 * 24 * 3600}" in refresh
    assert "path=/api/v1/auth" in refresh
    assert "access_token" not in body
    [token] = auth_env.tokens("refresh")
    assert token.expires_at - token.created_at == timedelta(days=7)
    assert "auth.login" in auth_env.audit_actions()


def test_login_email_is_case_insensitive(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    assert auth_env.login("AMNA@example.com").status_code == 200


def test_login_wrong_password_2a(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    body = assert_error(auth_env.login(password="wrong password 1"), 401, "INVALID_CREDENTIALS")
    assert body["message"] == "Invalid email or password"
    assert auth_env.user().failed_login_count == 1
    assert "auth.login_failed" in auth_env.audit_actions()


def test_login_unknown_email_gives_the_same_answer_2a(auth_env: AuthEnv) -> None:
    body = assert_error(auth_env.login("ghost@example.com"), 401, "INVALID_CREDENTIALS")
    assert body["message"] == "Invalid email or password"


def test_successful_login_resets_failed_count(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    for _ in range(3):
        auth_env.login(password="wrong password 1")
    assert auth_env.login().status_code == 200
    assert auth_env.user().failed_login_count == 0


def test_fifth_failure_locks_the_account_for_15_minutes_2b(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    for _ in range(4):
        assert_error(auth_env.login(password="wrong password 1"), 401, "INVALID_CREDENTIALS")
    body = assert_error(auth_env.login(password="wrong password 1"), 423, "ACCOUNT_LOCKED")
    assert body["message"] == "Account locked, try again in 15 minutes"
    assert body["details"] == {"locked_until": "2026-12-01T09:15:00.000Z"}
    user = auth_env.user()
    assert user.account_status == "locked"
    assert user.locked_until == auth_env.clock.now + timedelta(minutes=15)
    assert "auth.account_locked" in auth_env.audit_actions()
    # Even the right password is refused while locked.
    auth_env.clock.advance(timedelta(minutes=14, seconds=59))
    assert_error(auth_env.login(), 423, "ACCOUNT_LOCKED")


def test_account_unlocks_after_15_minutes(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    for _ in range(5):
        auth_env.login(password="wrong password 1")
    auth_env.clock.advance(timedelta(minutes=15))
    assert auth_env.login().status_code == 200
    user = auth_env.user()
    assert user.account_status == "active"
    assert user.failed_login_count == 0
    assert user.locked_until is None


def test_failures_after_unlock_count_from_zero(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    for _ in range(5):
        auth_env.login(password="wrong password 1")
    auth_env.clock.advance(timedelta(minutes=16))
    assert_error(auth_env.login(password="wrong password 1"), 401, "INVALID_CREDENTIALS")
    assert auth_env.user().failed_login_count == 1


def test_professional_pending_approval_cannot_log_in_2c(auth_env: AuthEnv) -> None:
    auth_env.register_verified(
        "bilal@example.com", role="professional", profile=PROFESSIONAL_PROFILE
    )
    body = assert_error(auth_env.login("bilal@example.com"), 403, "ACCOUNT_PENDING_APPROVAL")
    assert body["message"] == "Awaiting administrator approval"
    assert "access_token" not in _set_cookies(auth_env.login("bilal@example.com"))


def test_unverified_account_cannot_log_in(auth_env: AuthEnv) -> None:
    auth_env.register()
    assert_error(auth_env.login(), 403, "ACCOUNT_PENDING_VERIFICATION")


def test_wrong_password_on_unverified_account_still_says_invalid(auth_env: AuthEnv) -> None:
    auth_env.register()
    assert_error(auth_env.login(password="wrong password 1"), 401, "INVALID_CREDENTIALS")


def test_me_returns_user_and_profile(auth_env: AuthEnv) -> None:
    auth_env.register_verified(profile={"city": "Karachi", "sex": "female"})
    auth_env.login()
    response = auth_env.client.get("/api/v1/users/me")
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["email"] == "amna@example.com"
    assert body["user"]["account_status"] == "active"
    assert "password_hash" not in body["user"]
    assert body["profile"]["city"] == "Karachi"
    assert body["profile"]["sex"] == "female"


def test_me_without_session_is_unauthenticated(auth_env: AuthEnv) -> None:
    assert_error(auth_env.client.get("/api/v1/users/me"), 401, "UNAUTHENTICATED")


def test_me_with_tampered_access_token(auth_env: AuthEnv) -> None:
    auth_env.client.cookies.set("access_token", "abc.def.ghi", domain="testserver", path="/")
    assert_error(auth_env.client.get("/api/v1/users/me"), 401, "UNAUTHENTICATED")


def test_access_token_expires_after_15_minutes(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    auth_env.login()
    auth_env.clock.advance(timedelta(minutes=14, seconds=59))
    assert auth_env.client.get("/api/v1/users/me").status_code == 200
    auth_env.clock.advance(timedelta(seconds=1))
    assert_error(auth_env.client.get("/api/v1/users/me"), 401, "UNAUTHENTICATED")


def test_refresh_rotates_the_refresh_token(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    auth_env.login()
    old_refresh = auth_env.client.cookies.get("refresh_token", path="/api/v1/auth")
    auth_env.clock.advance(timedelta(minutes=20))
    response = auth_env.client.post("/api/v1/auth/refresh")
    assert response.status_code == 200
    assert response.json()["role"] == "patient"
    cookies = _set_cookies(response)
    assert {"access_token", "refresh_token"} <= set(cookies)
    new_refresh = auth_env.client.cookies.get("refresh_token", path="/api/v1/auth")
    assert new_refresh
    assert new_refresh != old_refresh
    # The new access token works again after the old one expired.
    assert auth_env.client.get("/api/v1/users/me").status_code == 200
    tokens = auth_env.tokens("refresh")
    assert len(tokens) == 2
    assert sum(t.used_at is not None for t in tokens) == 1


def test_reused_refresh_token_is_rejected_5a(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    auth_env.login()
    old_refresh = auth_env.client.cookies.get("refresh_token", path="/api/v1/auth")
    assert auth_env.client.post("/api/v1/auth/refresh").status_code == 200
    replay = httpx.Cookies()
    replay.set("refresh_token", old_refresh or "", domain="testserver", path="/api/v1/auth")
    auth_env.client.cookies = replay
    assert_error(auth_env.client.post("/api/v1/auth/refresh"), 401, "SESSION_EXPIRED")


def test_refresh_token_expires_after_7_days_5a(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    auth_env.login()
    auth_env.clock.advance(timedelta(days=7))
    assert_error(auth_env.client.post("/api/v1/auth/refresh"), 401, "SESSION_EXPIRED")


def test_refresh_without_cookie_5a(auth_env: AuthEnv) -> None:
    assert_error(auth_env.client.post("/api/v1/auth/refresh"), 401, "SESSION_EXPIRED")


def test_logout_revokes_refresh_and_clears_cookies(auth_env: AuthEnv) -> None:
    auth_env.register_verified()
    auth_env.login()
    old_refresh = auth_env.client.cookies.get("refresh_token", path="/api/v1/auth")
    response = auth_env.client.post("/api/v1/auth/logout")
    assert response.status_code == 204
    assert response.content == b""
    cookies = _set_cookies(response)
    for name in ("access_token", "refresh_token"):
        assert "max-age=0" in cookies[name]
        assert "httponly" in cookies[name]
    assert "path=/api/v1/auth" in cookies["refresh_token"]
    assert auth_env.client.cookies.get("access_token") is None
    assert all(t.used_at is not None for t in auth_env.tokens("refresh"))
    assert "auth.logout" in auth_env.audit_actions()
    replay = httpx.Cookies()
    replay.set("refresh_token", old_refresh or "", domain="testserver", path="/api/v1/auth")
    auth_env.client.cookies = replay
    assert_error(auth_env.client.post("/api/v1/auth/refresh"), 401, "SESSION_EXPIRED")


def test_logout_without_session_still_succeeds(auth_env: AuthEnv) -> None:
    response = auth_env.client.post("/api/v1/auth/logout")
    assert response.status_code == 204


def test_login_body_validation_uses_the_envelope(auth_env: AuthEnv) -> None:
    response = auth_env.client.post("/api/v1/auth/login", json={"email": "a@b.co"})
    body = assert_error(response, 422, "VALIDATION_ERROR")
    assert body["details"][0]["loc"] == ["body", "password"]  # type: ignore[index]
    assert STRONG_PASSWORD not in response.text
