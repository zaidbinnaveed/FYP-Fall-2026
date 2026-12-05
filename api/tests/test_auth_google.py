"""Google sign-in (gap: not in the SDS) and the public auth configuration endpoint."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.adapters.google_identity import GoogleIdentity, GoogleIdTokenVerifier
from app.core.config import get_settings
from app.main import create_app
from tests.auth_support import AuthEnv, FakeGoogle, assert_error, build_auth_env

GOOGLE = "/api/v1/auth/google"
CLIENT_ID = "123-abc.apps.googleusercontent.com"


def _identity(email: str, verified: bool = True, name: str | None = "Sara Ahmed") -> GoogleIdentity:
    return GoogleIdentity(subject="1234567890", email=email, email_verified=verified, name=name)


@pytest.fixture
def unconfigured_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[AuthEnv]:
    yield from build_auth_env(monkeypatch, tmp_path, google=None)


def test_config_reports_google_not_configured(unconfigured_env: AuthEnv) -> None:
    response = unconfigured_env.client.get("/api/v1/auth/config")
    assert response.status_code == 200
    assert response.json() == {
        "google_client_id": None,
        "demo_mode": False,
        "email_delivery": False,
    }


def test_config_reports_the_client_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_CLIENT_ID", CLIENT_ID)
    get_settings.cache_clear()
    app = create_app(get_settings())
    with TestClient(app) as client:
        assert client.get("/api/v1/auth/config").json()["google_client_id"] == CLIENT_ID
    # The real verifier (google-auth, audience = GOOGLE_CLIENT_ID) is wired in.
    assert isinstance(app.state.google_verifier, GoogleIdTokenVerifier)


def test_google_sign_in_not_configured(unconfigured_env: AuthEnv) -> None:
    response = unconfigured_env.client.post(GOOGLE, json={"id_token": "anything"})
    assert_error(response, 503, "GOOGLE_NOT_CONFIGURED")


def test_google_sign_in_creates_an_active_patient(
    auth_env: AuthEnv, fake_google: FakeGoogle
) -> None:
    fake_google.identities["good"] = _identity("Sara@Gmail.com")
    response = auth_env.client.post(GOOGLE, json={"id_token": "good"})
    assert response.status_code == 200
    body = response.json()
    assert body["role"] == "patient"
    assert body["full_name"] == "Sara Ahmed"
    assert auth_env.client.cookies.get("access_token")
    user = auth_env.user("sara@gmail.com")
    assert user.account_status == "active"
    assert user.password_hash.startswith("$argon2id$")
    me = auth_env.client.get("/api/v1/users/me").json()
    assert me["user"]["email"] == "sara@gmail.com"
    assert me["profile"] is not None
    actions = auth_env.audit_actions()
    assert "auth.register" in actions
    assert "auth.login" in actions


def test_google_sign_in_reuses_an_existing_account(
    auth_env: AuthEnv, fake_google: FakeGoogle
) -> None:
    auth_env.register_verified("sara@gmail.com")
    fake_google.identities["good"] = _identity("sara@gmail.com")
    response = auth_env.client.post(GOOGLE, json={"id_token": "good"})
    assert response.status_code == 200
    assert response.json()["full_name"] == "Amna Khan"


def test_google_sign_in_verifies_a_pending_account(
    auth_env: AuthEnv, fake_google: FakeGoogle
) -> None:
    auth_env.register("sara@gmail.com")
    fake_google.identities["good"] = _identity("sara@gmail.com")
    assert auth_env.client.post(GOOGLE, json={"id_token": "good"}).status_code == 200
    assert auth_env.user("sara@gmail.com").account_status == "active"


def test_google_sign_in_respects_pending_approval(
    auth_env: AuthEnv, fake_google: FakeGoogle
) -> None:
    auth_env.register(
        "dr@gmail.com",
        role="professional",
        profile={"designation": "Consultant", "specialty": "dentist", "institution": "Clinic"},
    )
    fake_google.identities["good"] = _identity("dr@gmail.com")
    response = auth_env.client.post(GOOGLE, json={"id_token": "good"})
    assert_error(response, 403, "ACCOUNT_PENDING_APPROVAL")


def test_google_sign_in_invalid_token(auth_env: AuthEnv) -> None:
    response = auth_env.client.post(GOOGLE, json={"id_token": "forged"})
    assert_error(response, 401, "GOOGLE_TOKEN_INVALID")


def test_google_sign_in_unverified_email(auth_env: AuthEnv, fake_google: FakeGoogle) -> None:
    fake_google.identities["unverified"] = _identity("x@gmail.com", verified=False)
    response = auth_env.client.post(GOOGLE, json={"id_token": "unverified"})
    assert_error(response, 401, "GOOGLE_TOKEN_INVALID")


def test_google_redirect_validates_csrf_and_creates_session(
    auth_env: AuthEnv, fake_google: FakeGoogle
) -> None:
    fake_google.identities["test-token"] = _identity("redirect@gmail.com")
    callback = f"{GOOGLE}/callback"
    fields = {"credential": "test-token", "g_csrf_token": "browser-token"}
    blocked = auth_env.client.post(callback, data=fields, follow_redirects=False)
    assert blocked.status_code == 303
    assert blocked.headers["location"].endswith("/login?google=failed")
    assert auth_env.client.cookies.get("access_token") is None

    auth_env.client.cookies.set("g_csrf_token", "browser-token")
    result = auth_env.client.post(callback, data=fields, follow_redirects=False)
    assert result.status_code == 303
    assert result.headers["location"].endswith("/screening")
    assert auth_env.client.get("/api/v1/users/me").json()["user"]["email"] == "redirect@gmail.com"
    assert auth_env.client.get("/api/v1/users/admin-access").status_code == 403
    assert auth_env.client.post("/api/v1/auth/logout").status_code == 204
    assert auth_env.client.get("/api/v1/users/me").status_code == 401
