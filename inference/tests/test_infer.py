"""POST /internal/infer and POST /internal/models/load against dummy-v0 and tiny fixture runs."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from inference_service.config import Settings
from inference_service.main import create_app
from inference_service.registry import DUMMY_TAG, model_version_id_for
from tests.conftest import ENVELOPE_KEYS, write_run

DUMMY_ID = str(model_version_id_for(DUMMY_TAG))
SDS_FIELDS = {
    "model_version_id",
    "oscc_probability",
    "outcome",
    "explanation_map_uri",
    "inference_ms",
}


def test_models_lists_dummy_as_default_without_checkpoints(client: TestClient) -> None:
    models = client.get("/internal/models").json()
    assert [m["version_tag"] for m in models] == [DUMMY_TAG]
    assert models[0]["is_default"] is True


def test_infer_with_dummy_returns_the_sds_fields(client: TestClient) -> None:
    response = client.post(
        "/internal/infer", json={"image_uri": "tissue.png", "model_version_ids": [DUMMY_ID]}
    )
    assert response.status_code == 200, response.text
    [item] = response.json()
    assert set(item) >= SDS_FIELDS
    assert item["model_version_id"] == DUMMY_ID
    assert 0.0 <= item["oscc_probability"] <= 1.0
    assert item["outcome"] in {"oscc_suspected", "inconclusive", "non_oscc"}
    assert item["explanation_map_uri"] is None  # the dummy has nothing to explain
    assert isinstance(item["inference_ms"], int)
    assert item["patch_count"] == 6  # 672 x 448 -> 3 x 2 grid tiles, all tissue
    assert item["tiling_mode"] == "grid"
    assert item["he_check"]["passed"] is True
    assert (item["decision_threshold"], item["inconclusive_margin"]) == (0.5, 0.05)


def test_empty_model_list_uses_the_default_model(client: TestClient) -> None:
    response = client.post("/internal/infer", json={"image_uri": "tissue.png"})
    assert response.status_code == 200
    assert response.json()[0]["model_version_id"] == DUMMY_ID


def test_non_he_image_is_rejected_with_envelope(client: TestClient) -> None:
    response = client.post(
        "/internal/infer",
        json={"image_uri": "blue.png", "model_version_ids": [DUMMY_ID]},
        headers={"X-Request-ID": "trace-00000777"},
    )
    assert response.status_code == 422
    body = response.json()
    assert set(body) == ENVELOPE_KEYS
    assert body["error_code"] == "NOT_HE_IMAGE"
    assert body["message"] == "This does not appear to be an H&E-stained histopathology image"
    assert body["details"]["passed"] is False
    assert body["details"]["failed"]
    assert body["request_id"] == "trace-00000777"


@pytest.mark.parametrize("uri", ["../outside.png", "s3://bucket/key.png"])
def test_image_uri_outside_upload_dir_is_rejected(client: TestClient, uri: str) -> None:
    response = client.post("/internal/infer", json={"image_uri": uri})
    assert response.status_code == 422
    assert response.json()["error_code"] == "VALIDATION_ERROR"


def test_missing_and_undecodable_images(client: TestClient) -> None:
    missing = client.post("/internal/infer", json={"image_uri": "nope.png"})
    assert missing.status_code == 404
    assert missing.json()["error_code"] == "NOT_FOUND"
    broken = client.post("/internal/infer", json={"image_uri": "broken.png"})
    assert broken.status_code == 422
    assert broken.json()["error_code"] == "VALIDATION_ERROR"


def test_unknown_model_version_is_not_found(client: TestClient) -> None:
    response = client.post(
        "/internal/infer",
        json={"image_uri": "tissue.png", "model_version_ids": [str(uuid.uuid4())]},
    )
    assert response.status_code == 404
    assert set(response.json()) == ENVELOPE_KEYS


def test_request_validation_uses_envelope(client: TestClient) -> None:
    response = client.post("/internal/infer", json={"model_version_ids": ["not-a-uuid"]})
    assert response.status_code == 422
    assert response.json()["error_code"] == "VALIDATION_ERROR"


def test_load_dummy_under_the_api_uuid_then_infer(client: TestClient) -> None:
    api_id = str(uuid.uuid4())
    response = client.post(
        "/internal/models/load", json={"model_version_id": api_id, "weights_uri": DUMMY_TAG}
    )
    assert response.json() == {"loaded": True, "smoke_test_passed": True}
    infer = client.post(
        "/internal/infer", json={"image_uri": "tissue.png", "model_version_ids": [api_id]}
    )
    assert infer.json()[0]["model_version_id"] == api_id


@pytest.fixture
def fixture_runs(tmp_path: Path, settings: Settings) -> Settings:
    runs, checkpoints = tmp_path / "runs", tmp_path / "checkpoints"
    write_run(runs, checkpoints, "20260101T000000Z_efficientnet_b0_42", "efficientnet_b0", auc=0.95)
    return settings.model_copy(update={"model_checkpoint_dir": checkpoints, "model_runs_dir": runs})


def test_load_real_format_checkpoint_and_smoke_test(fixture_runs: Settings) -> None:
    client = TestClient(create_app(fixture_runs), raise_server_exceptions=False)
    weights = (
        fixture_runs.model_checkpoint_dir  # type: ignore[operator]
        / "20260101T000000Z_efficientnet_b0_42"
        / "checkpoints"
        / "best.pt"
    )
    api_id = str(uuid.uuid4())
    response = client.post(
        "/internal/models/load", json={"model_version_id": api_id, "weights_uri": weights.as_uri()}
    )
    assert response.json() == {"loaded": True, "smoke_test_passed": True}
    assert client.get("/readyz").json()["models_loaded"] == 1


def test_load_missing_weights_reports_not_loaded(fixture_runs: Settings) -> None:
    client = TestClient(create_app(fixture_runs), raise_server_exceptions=False)
    response = client.post(
        "/internal/models/load",
        json={"model_version_id": str(uuid.uuid4()), "weights_uri": "nope/checkpoints/best.pt"},
    )
    assert response.json() == {"loaded": False, "smoke_test_passed": False}


def test_load_weights_outside_checkpoint_dir_is_rejected(fixture_runs: Settings) -> None:
    client = TestClient(create_app(fixture_runs), raise_server_exceptions=False)
    response = client.post(
        "/internal/models/load",
        json={"model_version_id": str(uuid.uuid4()), "weights_uri": "../uploads/tissue.png"},
    )
    assert response.status_code == 422
    assert response.json()["error_code"] == "VALIDATION_ERROR"


def test_infer_with_cnn_writes_a_gradcam_explanation(fixture_runs: Settings) -> None:
    client = TestClient(create_app(fixture_runs), raise_server_exceptions=False)
    models = client.get("/internal/models").json()
    default = next(m for m in models if m["is_default"])
    assert default["architecture"] == "efficientnet_b0"
    assert default["decision_threshold"] == 0.4  # read from evaluation.json
    response = client.post("/internal/infer", json={"image_uri": "tissue.png"})
    assert response.status_code == 200, response.text
    [item] = response.json()
    assert item["explanation_map_uri"].startswith("file:")
    png = Path(fixture_runs.explanation_dir or "") / Path(item["explanation_map_uri"]).name
    assert png.is_file()
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_default_model_follows_the_sds_rule_and_can_be_overridden(
    tmp_path: Path, settings: Settings
) -> None:
    runs, checkpoints = tmp_path / "runs", tmp_path / "checkpoints"
    write_run(
        runs, checkpoints, "r1_efficientnet_b0_42", "efficientnet_b0", auc=0.9912, recall=0.97
    )
    write_run(runs, checkpoints, "r2_resnet50_42", "resnet50", auc=0.9908, recall=0.99)
    configured = settings.model_copy(
        update={"model_checkpoint_dir": checkpoints, "model_runs_dir": runs}
    )
    models = TestClient(create_app(configured)).get("/internal/models").json()
    # AUC ties at 3 decimals (0.991) -> higher recall wins
    assert next(m for m in models if m["is_default"])["version_tag"] == "r2_resnet50_42"
    overridden = configured.model_copy(update={"default_model": "efficientnet_b0"})
    models = TestClient(create_app(overridden)).get("/internal/models").json()
    assert next(m for m in models if m["is_default"])["version_tag"] == "r1_efficientnet_b0_42"
