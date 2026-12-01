"""Shared fixtures. Everything here runs on CPU without real checkpoints or data.

H&E-like test images come from the research package's synthetic patch generator; the H&E
profile is calibrated on such images, so the colour check behaves on them as the real profile
does on real micrographs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import torch
import yaml
from fastapi.testclient import TestClient
from numpy.typing import NDArray
from oscc_ml.config import RunSettings, load_protocol
from oscc_ml.data.synthetic import synthetic_patch
from oscc_ml.models.factory import build_model
from oscc_ml.preprocess.he_check import calibrate, he_features
from PIL import Image

from inference_service.config import Settings
from inference_service.main import create_app

ENVELOPE_KEYS = {"error_code", "message", "details", "request_id"}


def he_like(seed: int, label: int = 1, size: tuple[int, int] = (672, 448)) -> NDArray[np.uint8]:
    rng = np.random.default_rng(seed)
    width, height = size
    rows = [
        np.concatenate([synthetic_patch(rng, label, 224) for _ in range(width // 224)], axis=1)
        for _ in range(height // 224)
    ]
    return np.concatenate(rows, axis=0)


@pytest.fixture(autouse=True)
def _isolated_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests build their own Settings; a developer's MODEL_* variables must not leak in
    (test_real_checkpoints reads them at import time)."""
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)


@pytest.fixture(scope="session")
def he_profile_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("profile") / "he_profile.json"
    calibrate([he_features(he_like(s, s % 2)) for s in range(12)]).save(path)
    return path


@pytest.fixture
def upload_dir(tmp_path: Path) -> Path:
    folder = tmp_path / "uploads"
    folder.mkdir()
    Image.fromarray(he_like(100)).save(folder / "tissue.png")
    Image.fromarray(np.full((448, 448, 3), (40, 90, 200), dtype=np.uint8)).save(folder / "blue.png")
    (folder / "broken.png").write_bytes(b"not an image")
    return folder


def write_run(
    runs_dir: Path,
    checkpoint_dir: Path,
    name: str,
    architecture: str,
    *,
    threshold: float = 0.4,
    margin: float = 0.05,
    auc: float = 0.9,
    recall: float = 0.9,
    seed: int = 0,
) -> Path:
    """A completed, evaluated run folder plus a format-2 ``best.pt`` of a randomly initialised
    model (same files and keys as `oscc-ml train` / `oscc-ml evaluate`)."""
    run_dir = runs_dir / name
    run_dir.mkdir(parents=True)
    info: dict[str, Any] = {
        "purpose": "train",
        "status": "completed",
        "architecture": architecture,
        "smoke": False,
        "dataset_version": "oscc-unified-v1",
        "seed": 42,
    }
    (run_dir / "run_info.json").write_text(json.dumps(info), "utf-8")
    evaluation = {
        "threshold": {"threshold": threshold, "rule": "test fixture"},
        "inconclusive_margin": margin,
        "test": {"auc_roc": {"estimate": auc}, "recall": {"estimate": recall}},
    }
    (run_dir / "evaluation.json").write_text(json.dumps(evaluation), "utf-8")
    run = RunSettings(
        purpose="train",
        smoke=False,
        seed=42,
        epochs=1,
        batch_size=32,
        num_workers=0,
        pretrained=False,
        deterministic="warn",
        device="cpu",
        dataset_version="oscc-unified-v1",
        lr=1e-4,
        lr_source="fixture",
    )
    config = {
        "architecture": architecture,
        "protocol": load_protocol().model_dump(mode="json"),
        "run": run.model_dump(mode="json"),
    }
    (run_dir / "config.resolved.yaml").write_text(yaml.safe_dump(config), "utf-8")
    torch.manual_seed(seed)
    model = build_model(architecture, pretrained=False)
    checkpoint = checkpoint_dir / name / "checkpoints" / "best.pt"
    checkpoint.parent.mkdir(parents=True)
    torch.save({"epoch": 1, "state_dict": model.state_dict()}, checkpoint)
    return checkpoint


@pytest.fixture
def settings(tmp_path: Path, upload_dir: Path, he_profile_path: Path) -> Settings:
    return Settings(
        app_env="test",
        inference_upload_dir=upload_dir,
        explanation_dir=tmp_path / "explanations",
        he_profile_path=he_profile_path,
    )


@pytest.fixture
def client(settings: Settings) -> TestClient:
    return TestClient(create_app(settings), raise_server_exceptions=False)
