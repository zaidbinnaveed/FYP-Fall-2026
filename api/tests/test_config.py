from __future__ import annotations

import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings

ENV_EXAMPLE = Path(__file__).resolve().parents[2] / "infrastructure" / ".env.example"


def test_missing_required_variable_fails_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL")
    with pytest.raises(ValidationError, match="database_url"):
        Settings()


def test_signed_url_ttl_above_ten_minutes_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STORAGE_SIGNED_URL_TTL_SECONDS", "601")
    with pytest.raises(ValidationError, match="600"):
        Settings()


def test_secrets_are_masked_in_repr(settings: Settings) -> None:
    text = repr(settings)
    assert "test-secret-key" not in text
    assert "test-only" not in text


def test_every_setting_is_documented_in_env_example() -> None:
    """CLAUDE.md: every variable must be listed in infrastructure/.env.example."""
    documented = set(re.findall(r"^([A-Z][A-Z0-9_]*)=", ENV_EXAMPLE.read_text(), re.MULTILINE))
    required = {name.upper() for name in Settings.model_fields}
    assert required <= documented, f"missing from .env.example: {sorted(required - documented)}"


DEMO_UNSET = (
    "DATABASE_URL",
    "STORAGE_ENDPOINT_URL",
    "STORAGE_PUBLIC_ENDPOINT_URL",
    "STORAGE_BUCKET",
    "STORAGE_ACCESS_KEY_ID",
    "STORAGE_SECRET_ACCESS_KEY",
    "JWT_SECRET",
    "COOKIE_SECURE",
)


def test_demo_profile_needs_no_docker_services(monkeypatch: pytest.MonkeyPatch) -> None:
    """APP_PROFILE=demo: SQLite, no storage, per-process JWT key, cookies without Secure."""
    for name in DEMO_UNSET:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("APP_PROFILE", "demo")
    settings = Settings()
    assert settings.is_demo
    assert settings.uses_sqlite
    assert settings.database_url.get_secret_value().startswith("sqlite+aiosqlite:///")
    assert settings.cookie_secure is False
    assert len(settings.jwt_secret.get_secret_value()) >= 32


def test_demo_profile_keeps_explicit_values(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_PROFILE", "demo")
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///E:/oscc-work/demo.db")
    settings = Settings()
    assert settings.database_url.get_secret_value() == "sqlite+aiosqlite:///E:/oscc-work/demo.db"
    assert settings.cookie_secure is True  # COOKIE_SECURE=true in the test environment
    assert settings.jwt_secret.get_secret_value() == "test-only-jwt-secret-0123456789abcdef"


def test_short_jwt_secret_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SECRET", "too-short")
    with pytest.raises(ValidationError, match="at least 32"):
        Settings()


def test_standard_profile_requires_jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("JWT_SECRET")
    with pytest.raises(ValidationError, match="jwt_secret"):
        Settings()


def test_cors_origins_are_split(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173, http://127.0.0.1:5173")
    assert Settings().cors_origins == ["http://localhost:5173", "http://127.0.0.1:5173"]
