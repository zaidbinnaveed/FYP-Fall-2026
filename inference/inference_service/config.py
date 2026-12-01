"""Service configuration, read only from environment variables (``infrastructure/.env.example``)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore", env_ignore_empty=True)

    app_env: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Model registry. Checkpoints: <MODEL_CHECKPOINT_DIR>/<run>/checkpoints/best.pt (as unpacked
    # from `oscc-ml pack-results` checkpoints.zip). Run folders: <MODEL_RUNS_DIR>/<run>/ with
    # run_info.json, config.resolved.yaml and evaluation.json (tau and margin are read from there).
    model_checkpoint_dir: Path | None = None
    model_runs_dir: Path | None = None
    # Run name, architecture or model_version_id of the default model. Empty: the SDS selection
    # rule (highest test AUC, recall as tie-breaker) applied to the run folders' evaluation.json.
    default_model: str | None = None
    max_loaded_models: int = Field(default=1, ge=1)
    inference_batch_size: int = Field(default=32, ge=1)
    explain_batch_size: int = Field(default=4, ge=1)

    # Local image URIs (path or file://) must resolve inside this folder.
    inference_upload_dir: Path | None = None
    # Explanation-map PNGs are written here; unset disables explanation maps.
    explanation_dir: Path | None = None
    # FR-2.2 colour profile; default: the research package's configs/he_profile.json.
    he_profile_path: Path | None = None
    max_image_bytes: int = Field(default=20 * 1024 * 1024, ge=1)
