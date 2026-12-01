"""Real trained checkpoints (skipped unless MODEL_CHECKPOINT_DIR and MODEL_RUNS_DIR are set).

Local run: see inference/README.md, "Local CPU demo". Loads only EfficientNet-B0 (the smallest)."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from oscc_ml.report.selection import rank

from inference_service.config import Settings
from inference_service.main import create_app

CHECKPOINTS = os.environ.get("MODEL_CHECKPOINT_DIR")
RUNS = os.environ.get("MODEL_RUNS_DIR")
pytestmark = pytest.mark.skipif(
    not (CHECKPOINTS and RUNS), reason="MODEL_CHECKPOINT_DIR / MODEL_RUNS_DIR not set"
)


@pytest.fixture
def client() -> TestClient:
    settings = Settings(model_checkpoint_dir=CHECKPOINTS, model_runs_dir=RUNS, default_model=None)
    return TestClient(create_app(settings), raise_server_exceptions=False)


def test_registry_reads_tau_and_selection_from_run_files(client: TestClient) -> None:
    models = [m for m in client.get("/internal/models").json() if m["architecture"] != "dummy"]
    assert models
    evaluations = {}
    for model in models:
        evaluation = json.loads(
            (Path(RUNS or "") / model["version_tag"] / "evaluation.json").read_text("utf-8")
        )
        evaluations[model["version_tag"]] = evaluation
        assert model["decision_threshold"] == evaluation["threshold"]["threshold"]
        assert model["inconclusive_margin"] == evaluation["inconclusive_margin"]
    default = next(m for m in models if m["is_default"])
    assert default["version_tag"] == rank(evaluations)[0]


def test_efficientnet_checkpoint_loads_and_passes_the_smoke_test(client: TestClient) -> None:
    models = client.get("/internal/models").json()
    effnet = next((m for m in models if m["architecture"] == "efficientnet_b0"), None)
    if effnet is None:
        pytest.skip("no EfficientNet-B0 run with a checkpoint")
    weights = Path(CHECKPOINTS or "") / effnet["version_tag"] / "checkpoints" / "best.pt"
    response = client.post(
        "/internal/models/load",
        json={"model_version_id": str(uuid.uuid4()), "weights_uri": weights.as_uri()},
    )
    assert response.json() == {"loaded": True, "smoke_test_passed": True}
