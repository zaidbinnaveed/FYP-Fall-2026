"""Helpers for the account tests: a SQLite-backed app, a controllable clock and fake adapters."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.adapters.email import ConsoleEmailAdapter
from app.adapters.google_identity import GoogleIdentity, GoogleTokenError
from app.core.config import get_settings
from app.db.models import AuditLog, AuthToken, User
from app.main import create_app

STRONG_PASSWORD = "correct horse 42"
NEW_PASSWORD = "brand new pass 7"


class FakeClock:
    def __init__(self, start: datetime) -> None:
        self.now = start

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta


@dataclass
class FakeGoogle:
    identities: dict[str, GoogleIdentity] = field(default_factory=dict)

    def verify(self, token: str) -> GoogleIdentity:
        if token not in self.identities:
            raise GoogleTokenError("bad token")
        return self.identities[token]


ENVELOPE_KEYS = {"error_code", "message", "details", "request_id"}


def assert_error(response: httpx.Response, status: int, code: str) -> dict[str, object]:
    """Every error uses the SDS envelope {error_code, message, details, request_id}."""
    assert response.status_code == status, response.text
    body = response.json()
    assert set(body) == ENVELOPE_KEYS
    assert body["error_code"] == code
    assert body["request_id"]
    assert body["request_id"] == response.headers["X-Request-ID"]
    return dict(body)


@dataclass
class AuthEnv:
    app: FastAPI
    client: TestClient
    clock: FakeClock
    email: ConsoleEmailAdapter

    def _run(self, statement: object) -> list[object]:
        async def query() -> list[object]:
            async with self.app.state.session_factory() as session:
                return list((await session.execute(statement)).scalars())

        portal = self.client.portal
        assert portal is not None
        return portal.call(query)

    def user(self, email: str = "amna@example.com") -> User:
        rows = self._run(select(User).where(User.email == email))
        assert len(rows) == 1
        row = rows[0]
        assert isinstance(row, User)
        return row

    def audit_actions(self) -> list[str]:
        return [row.action for row in self._run(select(AuditLog)) if isinstance(row, AuditLog)]

    def tokens(self, purpose: str) -> list[AuthToken]:
        rows = self._run(select(AuthToken).where(AuthToken.purpose == purpose))
        return [row for row in rows if isinstance(row, AuthToken)]

    def last_link_token(self, kind: str) -> str:
        for sent_kind, _to, link in reversed(self.email.sent):
            if sent_kind == kind:
                return parse_qs(urlparse(link).query)["token"][0]
        raise AssertionError(f"no {kind} email was sent")

    def register(self, email: str = "amna@example.com", **overrides: object) -> dict[str, object]:
        body: dict[str, object] = {
            "full_name": "Amna Khan",
            "email": email,
            "password": STRONG_PASSWORD,
            "role": "patient",
            "profile": {},
        }
        body.update(overrides)
        response = self.client.post("/api/v1/auth/register", json=body)
        assert response.status_code == 201, response.text
        return dict(response.json())

    def register_verified(self, email: str = "amna@example.com", **overrides: object) -> None:
        self.register(email, **overrides)
        token = self.last_link_token("email verification")
        response = self.client.post("/api/v1/auth/verify-email", json={"token": token})
        assert response.status_code == 200, response.text

    def login(
        self, email: str = "amna@example.com", password: str = STRONG_PASSWORD
    ) -> httpx.Response:
        return self.client.post("/api/v1/auth/login", json={"email": email, "password": password})


def build_auth_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, google: FakeGoogle | None = None
) -> Iterator[AuthEnv]:
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{(tmp_path / 'auth.db').as_posix()}")
    get_settings.cache_clear()
    app = create_app(get_settings())
    clock = FakeClock(datetime(2026, 12, 1, 9, 0, tzinfo=UTC))
    app.state.clock = clock
    app.state.google_verifier = google
    with TestClient(app, base_url="https://testserver", raise_server_exceptions=False) as client:
        yield AuthEnv(app=app, client=client, clock=clock, email=app.state.email)
