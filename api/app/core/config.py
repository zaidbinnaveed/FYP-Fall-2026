"""Application settings, read only from environment variables (NFR-SEC-09).

Every variable here must also appear in ``infrastructure/.env.example``; a test enforces it.
"""

from __future__ import annotations

import secrets
from functools import lru_cache
from typing import Any, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# NFR-SEC-06 / CLAUDE.md: signed URLs expire in at most 10 minutes.
MAX_SIGNED_URL_TTL_SECONDS = 600

# Demo profile (laptop, no Docker): SQLite through the same SQLAlchemy models, no object storage,
# e-mails written to the server log. Values below are used only when the variable is unset.
DEMO_DEFAULTS: dict[str, str] = {
    "database_url": "sqlite+aiosqlite:///./oscc-demo.db",
    "storage_endpoint_url": "http://storage.unused.invalid",
    "storage_public_endpoint_url": "http://storage.unused.invalid",
    "storage_bucket": "demo-unused",
    "storage_access_key_id": "demo-unused",
    "storage_secret_access_key": "demo-unused",
    "cookie_secure": "false",
}
MIN_JWT_SECRET_LENGTH = 32


class Settings(BaseSettings):
    """Typed view of the process environment. Required values have no default."""

    model_config = SettingsConfigDict(
        env_file=None, extra="ignore", case_sensitive=False, hide_input_in_errors=True
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_profile: Literal["standard", "demo"] = "standard"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Database (PostgreSQL 16 + pgvector). Required.
    database_url: SecretStr

    # Object storage (S3-compatible). Required.
    storage_endpoint_url: str
    storage_public_endpoint_url: str
    storage_region: str = "us-east-1"
    storage_bucket: str = Field(min_length=3, max_length=63)
    storage_access_key_id: SecretStr
    storage_secret_access_key: SecretStr
    storage_signed_url_ttl_seconds: int = Field(default=MAX_SIGNED_URL_TTL_SECONDS, gt=0)

    # Internal services.
    inference_url: str = "http://inference:8001"
    inference_timeout_seconds: float = Field(default=120.0, gt=0)
    screening_upload_dir: str = ""
    explanation_dir: str = ""
    screening_max_upload_bytes: int = Field(default=20 * 1024 * 1024, gt=0)
    explanation_url_ttl_seconds: int = Field(default=600, gt=0, le=600)
    demo_outbox_file: str = ""

    # Worker.
    worker_poll_interval_seconds: int = Field(default=60, gt=0)
    worker_heartbeat_file: str = "/tmp/oscc-worker-heartbeat"  # noqa: S108 - container-local file

    # Dependency probe timeout used by /readyz.
    readiness_timeout_seconds: float = Field(default=2.0, gt=0)

    # Guarded project assistant (errata E18 update, 1 Dec 2026). Groq OpenAI-compatible API.
    # An empty key is allowed and leaves provider-backed answers unavailable.
    groq_api_key: SecretStr = SecretStr("")
    groq_model: str = Field(default="openai/gpt-oss-120b", min_length=1)
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_timeout_seconds: float = Field(default=20.0, gt=0)
    groq_max_retries: int = Field(default=1, ge=0, le=3)
    groq_retry_backoff_seconds: float = Field(default=1.0, ge=0)
    groq_max_completion_tokens: int = Field(default=1600, gt=0, le=4096)
    # Sent only when non-empty (gpt-oss models accept low | medium | high).
    groq_reasoning_effort: Literal["", "low", "medium", "high"] = "medium"
    assistant_rate_limit_per_minute: int = Field(default=10, gt=0)
    assistant_prompt_token_budget: int = Field(default=4500, ge=200)
    # Folder holding README.md and docs/; empty = the repository root next to api/.
    assistant_docs_root: str = ""
    # Verified helpline wording shown on the distress path. Empty by default: never invent numbers.
    helpline_text: str = ""
    # Accounts (FR-1.x, NFR-SEC-01/03/05). JWT_SECRET signs the 15-minute access token (HS256).
    jwt_secret: SecretStr
    # Secure flag on the auth cookies; false only for plain-http localhost development.
    cookie_secure: bool = True
    # Comma-separated browser origins allowed to call the API with credentials.
    cors_allowed_origins: str = "http://localhost:5173"
    # Base URL of the SPA, used to build verification and password-reset links.
    public_app_url: str = "http://localhost:5173"
    # OAuth client ID for Google sign-in; empty = Google sign-in is not configured.
    google_client_id: str = ""
    smtp_host: str = ""
    smtp_port: int = Field(default=587, gt=0, le=65535)
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_from: str = ""
    maps_api_key: SecretStr = SecretStr("")

    @property
    def email_configured(self) -> bool:
        return bool(
            self.smtp_host
            and self.smtp_username
            and self.smtp_password.get_secret_value()
            and self.smtp_from
        )

    @model_validator(mode="before")
    @classmethod
    def _demo_profile_defaults(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        profile = str(data.get("app_profile", "standard")).lower()
        if profile == "demo":
            for key, value in DEMO_DEFAULTS.items():
                data.setdefault(key, value)
            # A per-process key: demo sessions end when the server restarts.
            data.setdefault("jwt_secret", secrets.token_urlsafe(48))
        return data

    @field_validator("jwt_secret")
    @classmethod
    def _jwt_secret_long_enough(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < MIN_JWT_SECRET_LENGTH:
            raise ValueError(f"JWT_SECRET must be at least {MIN_JWT_SECRET_LENGTH} characters")
        return value

    @property
    def is_demo(self) -> bool:
        return self.app_profile == "demo"

    @property
    def uses_sqlite(self) -> bool:
        return self.database_url.get_secret_value().startswith("sqlite")

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    @field_validator("storage_signed_url_ttl_seconds")
    @classmethod
    def _ttl_within_limit(cls, value: int) -> int:
        if value > MAX_SIGNED_URL_TTL_SECONDS:
            raise ValueError(
                "STORAGE_SIGNED_URL_TTL_SECONDS must be "
                f"<= {MAX_SIGNED_URL_TTL_SECONDS} (NFR-SEC-06)"
            )
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load settings once per process. Fails fast if a required variable is missing."""
    return Settings()
