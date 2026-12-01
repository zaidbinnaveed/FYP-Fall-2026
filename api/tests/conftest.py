"""Shared fixtures. Tests never need real secrets: dummy values are injected here."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app
from tests.auth_support import AuthEnv, FakeGoogle, build_auth_env

TEST_ENV = {
    "APP_ENV": "test",
    "LOG_LEVEL": "INFO",
    "DATABASE_URL": "postgresql+asyncpg://oscc:test-only@localhost:5432/oscc",
    "STORAGE_ENDPOINT_URL": "http://storage.internal:8333",
    "STORAGE_PUBLIC_ENDPOINT_URL": "http://localhost:8333",
    "STORAGE_REGION": "us-east-1",
    "STORAGE_BUCKET": "oscc-private",
    "STORAGE_ACCESS_KEY_ID": "test-access-key",
    "STORAGE_SECRET_ACCESS_KEY": "test-secret-key",
    "STORAGE_SIGNED_URL_TTL_SECONDS": "600",
    "INFERENCE_URL": "http://inference:8001",
    "WORKER_POLL_INTERVAL_SECONDS": "60",
    "WORKER_HEARTBEAT_FILE": "oscc-test-heartbeat",  # tests that write it use tmp_path
    "READINESS_TIMEOUT_SECONDS": "0.5",
    # Assistant: never a real key or host in tests (a developer shell may have GROQ_API_KEY set).
    "GROQ_API_KEY": "",
    "GROQ_BASE_URL": "http://groq.invalid/openai/v1",
    "GROQ_RETRY_BACKOFF_SECONDS": "0",
    "ASSISTANT_RATE_LIMIT_PER_MINUTE": "10",
    "ASSISTANT_DOCS_ROOT": "",
    "HELPLINE_TEXT": "",
    "JWT_SECRET": "test-only-jwt-secret-0123456789abcdef",
    "COOKIE_SECURE": "true",
    "CORS_ALLOWED_ORIGINS": "http://localhost:5173",
    "PUBLIC_APP_URL": "http://localhost:5173",
    "GOOGLE_CLIENT_ID": "",
}


@pytest.fixture(autouse=True)
def _test_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    for key, value in TEST_ENV.items():
        monkeypatch.setenv(key, value)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def settings() -> Settings:
    return get_settings()


async def _ok() -> None:
    return None


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    application = create_app(settings)
    # Unit tests never touch real dependencies; readiness tests swap these per case.
    application.state.probes = {"db": _ok, "storage": _ok}
    return application


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def fake_google() -> FakeGoogle:
    return FakeGoogle()


@pytest.fixture
def auth_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fake_google: FakeGoogle
) -> Iterator[AuthEnv]:
    """App on a fresh SQLite database with a frozen clock and a fake Google verifier."""
    yield from build_auth_env(monkeypatch, tmp_path, fake_google)
