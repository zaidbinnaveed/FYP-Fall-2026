"""Application settings, read only from environment variables (NFR-SEC-09).

Every variable here must also appear in ``infrastructure/.env.example``; a test enforces it.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# NFR-SEC-06 / CLAUDE.md: signed URLs expire in at most 10 minutes.
MAX_SIGNED_URL_TTL_SECONDS = 600


class Settings(BaseSettings):
    """Typed view of the process environment. Required values have no default."""

    model_config = SettingsConfigDict(env_file=None, extra="ignore", case_sensitive=False)

    app_env: Literal["development", "test", "production"] = "development"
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

    # Worker.
    worker_poll_interval_seconds: int = Field(default=60, gt=0)
    worker_heartbeat_file: str = "/tmp/oscc-worker-heartbeat"  # noqa: S108 - container-local file

    # Dependency probe timeout used by /readyz.
    readiness_timeout_seconds: float = Field(default=2.0, gt=0)

    # Guarded project assistant (errata E18 update, 1 Dec 2026). Groq OpenAI-compatible API.
    # An empty key is allowed: the assistant then always answers with the canned fallback reply.
    groq_api_key: SecretStr = SecretStr("")
    groq_model: str = Field(default="openai/gpt-oss-120b", min_length=1)
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_timeout_seconds: float = Field(default=20.0, gt=0)
    groq_max_retries: int = Field(default=1, ge=0, le=3)
    groq_retry_backoff_seconds: float = Field(default=1.0, ge=0)
    groq_max_completion_tokens: int = Field(default=700, gt=0, le=4096)
    # Sent only when non-empty (gpt-oss models accept low | medium | high).
    groq_reasoning_effort: Literal["", "low", "medium", "high"] = "low"
    assistant_rate_limit_per_minute: int = Field(default=10, gt=0)
    assistant_prompt_token_budget: int = Field(default=2500, ge=200)
    # Folder holding README.md and docs/; empty = the repository root next to api/.
    assistant_docs_root: str = ""
    # Verified helpline wording shown on the distress path. Empty by default: never invent numbers.
    helpline_text: str = ""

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
