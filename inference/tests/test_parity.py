"""Preprocessing parity (CLAUDE.md section 4): the same image gives identical patch tensors and an
identical image probability through the training/evaluation path (``prepare`` tiling ->
``PatchWriter`` -> ``MemmapPatchDataset`` + ``EvalTransform`` -> ``trainer.predict`` ->
``aggregate_to_images``) and through the service (``POST /internal/infer``)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
import torch
from fastapi.testclient import TestClient
from oscc_ml.config import load_protocol
from oscc_ml.data.datasets import EvalTransform
from oscc_ml.data.processed import MemmapPatchDataset, PatchMeta, PatchWriter
from oscc_ml.eval.metrics import aggregate_to_images
from oscc_ml.models.factory import build_model
from oscc_ml.preprocess import tile_image
from oscc_ml.preprocess.he_check import calibrate, he_features
from oscc_ml.train.trainer import epoch_generator, make_loader, predict
from PIL import Image

from inference_service import engine
from inference_service.config import Settings
from inference_service.main import create_app
from inference_service.registry import spec_from_run, tiling_params
from tests.conftest import he_like, write_run

RUN = "20260101T000000Z_efficientnet_b0_42"


def _training_path(
    rgb: np.ndarray, root: Path, checkpoint: Path
) -> tuple[list[torch.Tensor], float]:
    protocol = load_protocol()
    tiles = tile_image(rgb, tiling_params(protocol.data.tiling))
    with PatchWriter(root, "test", 224) as writer:
        for i, patch in enumerate(tiles.patches):
            writer.add(patch, PatchMeta("img", i, 1, "g", "fixture", "400x"))
    (root / "dataset.json").write_text(json.dumps({"patch_size": 224}), "utf-8")
    dataset = MemmapPatchDataset(root, "test", EvalTransform(protocol.data.normalization))
    model = build_model("efficientnet_b0", pretrained=False)
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    model.load_state_dict(state["state_dict"])
    loader = make_loader(dataset, 32, False, 0, epoch_generator(42, 0))
    patches, _ = predict(model, loader, dataset, torch.device("cpu"), False)
    probability = float(aggregate_to_images(patches)["oscc_probability"].iloc[0])
    return [dataset[i][0] for i in range(len(dataset))], probability


# (448, 672): 2 x 3 grid tiles; (440, 440): both sides < 448 -> whole image resized to one patch
@pytest.mark.parametrize("shape", [(448, 672), (440, 440)])
def test_training_and_service_paths_are_identical(
    tmp_path: Path, settings: Settings, shape: tuple[int, int]
) -> None:
    runs, checkpoints = tmp_path / "runs", tmp_path / "checkpoints"
    checkpoint = write_run(runs, checkpoints, RUN, "efficientnet_b0", seed=7)
    rgb = np.ascontiguousarray(he_like(3)[: shape[0], : shape[1]])
    # parity is about preprocessing, not the colour check: a profile that includes this crop
    profile = tmp_path / "he_profile.json"
    calibrate([he_features(he_like(s, s % 2)) for s in range(12)] + [he_features(rgb)]).save(
        profile
    )
    Image.fromarray(rgb).save(Path(settings.inference_upload_dir or "") / "parity.png")

    train_tensors, train_probability = _training_path(rgb, tmp_path / "prepared", checkpoint)

    spec = spec_from_run(runs / RUN, checkpoint)
    service_tensors = engine.patch_tensor(tile_image(rgb, spec.tiling).patches, spec)
    assert len(train_tensors) == len(service_tensors)
    for a, b in zip(train_tensors, service_tensors, strict=True):
        assert torch.equal(a, b)

    configured = settings.model_copy(
        update={
            "model_checkpoint_dir": checkpoints,
            "model_runs_dir": runs,
            "explanation_dir": None,
            "he_profile_path": profile,
        }
    )
    client = TestClient(create_app(configured))
    [item] = client.post("/internal/infer", json={"image_uri": "parity.png"}).json()
    assert item["architecture"] == "efficientnet_b0"
    assert item["patch_count"] == len(train_tensors)
    assert item["oscc_probability"] == train_probability
