"""Explanation maps: Grad-CAM (CNNs), attention rollout (ViT), stitching and the PNG overlay."""

from __future__ import annotations

import uuid
from pathlib import Path

import numpy as np
import pytest
import torch
from oscc_ml.config import load_protocol
from oscc_ml.models.factory import build_model
from oscc_ml.preprocess import IMAGENET_MEAN, IMAGENET_STD
from PIL import Image

from inference_service import engine, explain
from inference_service.registry import ModelSpec, tiling_params
from tests.conftest import he_like


def _loaded(architecture: str, family: str) -> engine.LoadedModel:
    torch.manual_seed(0)
    model = build_model(architecture, pretrained=False).eval()
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    spec = ModelSpec(
        model_version_id=uuid.uuid4(),
        version_tag=f"test_{architecture}",
        architecture=architecture,
        family=family,
        decision_threshold=0.5,
        inconclusive_margin=0.05,
        tiling=tiling_params(load_protocol().data.tiling),
        mean=IMAGENET_MEAN,
        std=IMAGENET_STD,
    )
    return engine.LoadedModel(spec, model)


def _patches(n: int) -> list[np.ndarray]:
    image = he_like(5, size=(224 * n, 224))
    return [np.ascontiguousarray(image[:, i * 224 : (i + 1) * 224]) for i in range(n)]


def test_vit_rollout_does_not_change_the_probabilities() -> None:
    loaded = _loaded("vit_b_16", "ViT")
    patches = _patches(2)
    plain, none = engine.score(loaded, patches, 32, explain=False)
    with_maps, maps = engine.score(loaded, patches, 1, explain=True)
    assert none is None
    assert maps is not None
    assert len(maps) == 2
    assert maps[0].shape == (224, 224)
    assert np.all(np.isfinite(maps[0]))
    np.testing.assert_allclose(with_maps, plain, rtol=0, atol=1e-6)
    reference = torch.sigmoid(loaded.module(engine.patch_tensor(patches, loaded.spec)).squeeze(1))  # type: ignore[misc]
    np.testing.assert_allclose(plain, reference.tolist(), rtol=0, atol=1e-6)


@pytest.mark.parametrize("architecture", ["resnet50", "efficientnet_b0", "densenet121"])
def test_gradcam_gives_one_map_per_patch(architecture: str) -> None:
    loaded = _loaded(architecture, "CNN")
    maps = engine.gradcam(loaded, _patches(3), 2)
    assert maps is not None
    assert len(maps) == 3
    assert all(m.shape == (224, 224) and np.all(np.isfinite(m)) and m.min() >= 0 for m in maps)
    assert all(not p.requires_grad for p in loaded.module.parameters())  # type: ignore[union-attr]


def test_stitch_places_maps_at_tile_coordinates_and_min_max_scales() -> None:
    maps = [
        np.full((224, 224), 1.0, np.float32),
        np.full((224, 224), 3.0, np.float32),
        np.full((224, 224), 2.0, np.float32),
    ]
    heat = explain.stitch(maps, [(0, 0), (224, 448), (0, 224)], "grid", (500, 700))
    assert heat.shape == (500, 700)
    assert heat[10, 10] == pytest.approx(0.0)  # lowest scored value
    assert heat[10, 300] == pytest.approx(0.5)
    assert heat[300, 500] == pytest.approx(1.0)
    assert heat[480, 10] == 0.0  # not scored
    flat = explain.stitch([maps[0]], [(0, 0)], "grid", (300, 300))
    assert not flat.any()  # no contrast -> no colour
    resized = explain.stitch([maps[0]], [(0, 0)], "resize", (300, 400))
    assert resized.shape == (300, 400)


def test_overlay_png_is_written_and_capped(tmp_path: Path) -> None:
    rgb = he_like(1, size=(2240, 448))
    heat = np.linspace(0, 1, rgb.shape[0] * rgb.shape[1], dtype=np.float32).reshape(rgb.shape[:2])
    path = explain.save_overlay(rgb, heat, tmp_path / "x" / "map.png")
    with Image.open(path) as image:
        assert image.format == "PNG"
        assert max(image.size) == explain.MAX_SIDE
    zero = explain.overlay(rgb[:10, :10], np.zeros((10, 10), np.float32))
    assert np.array_equal(zero, rgb[:10, :10])  # no heat -> image unchanged


def test_robust_scaling_keeps_one_outlier_from_washing_out_rollout_maps() -> None:
    rng = np.random.default_rng(0)
    patch = rng.uniform(0.0, 0.1, size=(224, 224)).astype(np.float32)
    patch[0, 0] = 50.0
    plain = explain.stitch([patch], [(0, 0)], "grid", (224, 224))
    robust = explain.stitch([patch], [(0, 0)], "grid", (224, 224), robust=True)
    assert float(np.median(plain)) < 0.01
    assert float(np.mean(robust > 0.25)) > 0.3
    assert float(robust.max()) <= 1.0
    assert float(robust.min()) >= 0.0
