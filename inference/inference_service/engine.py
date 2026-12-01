"""Model loading, patch scoring and explanation maps (PyTorch, CPU).

Scoring reproduces ``oscc-ml evaluate`` exactly: the model is built with
``oscc_ml.models.factory.build_model(architecture, pretrained=False)``, ``best.pt`` (checkpoint
format 2, key ``state_dict``) is loaded with ``weights_only=True``, each patch goes through
``to_float_tensor`` + ``normalize`` (the training ``EvalTransform``), batches are scored under
``torch.no_grad()`` with ``sigmoid(model(x).squeeze(1).float())`` (``trainer.predict``), and the
image probability is ``oscc_ml.eval.metrics.aggregate_to_images`` (mean of patch probabilities).

Explanations (SDS SD3 message 26): Grad-CAM on the last convolutional stage for the CNNs, and
attention rollout (Abnar and Zuidema, 2020; head-averaged attention plus identity, re-normalised,
multiplied over the 12 layers; CLS row) for the ViT, folded layer by layer through forward hooks
during the scoring pass so the attention tensors of all layers are never held at once.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from numpy.typing import NDArray
from oscc_ml.eval.metrics import aggregate_to_images
from oscc_ml.models.factory import ViTBinary, attention_implementation, build_model
from oscc_ml.preprocess import normalize, to_float_tensor
from torch import nn

from inference_service.registry import ModelSpec

Patches = list[NDArray[np.uint8]]
HeatMaps = list[NDArray[np.float32]]
_CHUNK = 1 << 20


class ModelLoadError(RuntimeError):
    """The checkpoint is missing, corrupt or does not fit the architecture."""


@dataclass
class LoadedModel:
    spec: ModelSpec
    module: nn.Module | None  # None for dummy-v0


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def load_model(spec: ModelSpec) -> LoadedModel:
    if spec.is_dummy:
        return LoadedModel(spec, None)
    if spec.checkpoint is None or not spec.checkpoint.is_file():
        raise ModelLoadError(f"{spec.version_tag}: checkpoint missing")
    if spec.checkpoint_sha256 and sha256_file(spec.checkpoint) != spec.checkpoint_sha256:
        raise ModelLoadError(f"{spec.version_tag}: checkpoint SHA-256 differs from MANIFEST.json")
    try:
        model = build_model(spec.architecture, pretrained=False)
        state = torch.load(spec.checkpoint, map_location="cpu", weights_only=True, mmap=True)
        model.load_state_dict(state["state_dict"])
        del state
    except (OSError, RuntimeError, KeyError, ValueError) as exc:
        raise ModelLoadError(f"{spec.version_tag}: {type(exc).__name__}: {exc}") from exc
    model.eval()
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    return LoadedModel(spec, model)


def patch_tensor(patches: Patches, spec: ModelSpec) -> torch.Tensor:
    """N x 3 x H x W, exactly the training evaluation transform applied patch by patch."""
    return torch.stack([normalize(to_float_tensor(p), spec.mean, spec.std) for p in patches])


def image_probability(patch_probabilities: list[float]) -> float:
    frame = pd.DataFrame({"image_id": "image", "label": 0, "oscc_probability": patch_probabilities})
    return float(aggregate_to_images(frame)["oscc_probability"].iloc[0])


def _dummy_probabilities(patches: Patches) -> list[float]:
    """dummy-v0: mean patch intensity in [0, 1]. Deterministic, not a model of anything."""
    return [float(p.mean()) / 255.0 for p in patches]


class _Rollout:
    """Attention rollout accumulated by forward hooks on every ViT attention module."""

    def __init__(self, model: ViTBinary) -> None:
        from transformers.models.vit.modeling_vit import ViTAttention

        self.joint: torch.Tensor | None = None
        self.handles = [
            m.register_forward_hook(self._hook)
            for m in model.modules()
            if isinstance(m, ViTAttention)
        ]

    def _hook(self, module: nn.Module, args: Any, output: Any) -> None:
        del module, args
        weights = output[1].float().mean(dim=1)  # B x T x T, averaged over heads
        eye = torch.eye(weights.shape[-1], dtype=weights.dtype)
        weights = weights + eye
        weights = weights / weights.sum(dim=-1, keepdim=True)
        self.joint = weights if self.joint is None else weights @ self.joint

    def take(self) -> torch.Tensor:
        if self.joint is None:
            raise RuntimeError("attention rollout saw no attention layer")
        cls = self.joint[:, 0, 1:]
        side = round(cls.shape[-1] ** 0.5)
        self.joint = None
        return cls.reshape(-1, side, side)

    def close(self) -> None:
        for handle in self.handles:
            handle.remove()


def _upsample(maps: torch.Tensor, size: int) -> HeatMaps:
    resized = nn.functional.interpolate(
        maps.unsqueeze(1).float(), size=(size, size), mode="bilinear", align_corners=False
    )
    return [m.squeeze(0).numpy().astype(np.float32) for m in resized]


@torch.no_grad()
def _score(
    model: nn.Module, x: torch.Tensor, batch_size: int, on_batch: Callable[[], None] | None
) -> list[float]:
    probabilities: list[float] = []
    for start in range(0, len(x), batch_size):
        logits = model(x[start : start + batch_size]).squeeze(1).float()
        probabilities.extend(torch.sigmoid(logits).tolist())
        if on_batch is not None:
            on_batch()
    return probabilities


def score(
    loaded: LoadedModel, patches: Patches, batch_size: int, explain: bool
) -> tuple[list[float], HeatMaps | None]:
    """Per-patch OSCC probabilities and, for ViT with ``explain``, rollout maps (patch size)."""
    if loaded.module is None:
        return _dummy_probabilities(patches), None
    spec = loaded.spec
    x = patch_tensor(patches, spec)
    model = loaded.module
    if explain and isinstance(model, ViTBinary) and attention_implementation(model) == "eager":
        rollout = _Rollout(model)
        maps: list[torch.Tensor] = []
        try:
            probabilities = _score(model, x, batch_size, lambda: maps.append(rollout.take()))
        finally:
            rollout.close()
        return probabilities, _upsample(torch.cat(maps), spec.tiling.patch_size)
    return _score(model, x, batch_size, None), None


def _gradcam_layer(model: nn.Module, architecture: str) -> nn.Module:
    layers: dict[str, Callable[[Any], nn.Module]] = {
        "resnet50": lambda m: m.layer4,
        "efficientnet_b0": lambda m: m.features,
        "densenet121": lambda m: m.features,
    }
    return layers[architecture](model)


def gradcam(loaded: LoadedModel, patches: Patches, batch_size: int) -> HeatMaps | None:
    """Grad-CAM of the OSCC logit on the last convolutional stage, one map per patch."""
    model, spec = loaded.module, loaded.spec
    if model is None or spec.family != "CNN":
        return None
    layer = _gradcam_layer(model, spec.architecture)
    store: dict[str, torch.Tensor] = {}

    def keep_grad(grad: torch.Tensor) -> None:
        store["grad"] = grad

    def hook(module: nn.Module, args: Any, output: torch.Tensor) -> torch.Tensor:
        del module, args
        store["activation"] = output
        output.register_hook(keep_grad)  # type: ignore[no-untyped-call]
        return output.clone()  # later in-place ops (DenseNet's ReLU) must not touch the stored one

    handle = layer.register_forward_hook(hook)
    maps: list[torch.Tensor] = []
    try:
        x_all = patch_tensor(patches, spec)
        for start in range(0, len(x_all), batch_size):
            x = x_all[start : start + batch_size].clone().requires_grad_(True)
            with torch.enable_grad():
                model(x).squeeze(1).sum().backward()
            activation, grad = store["activation"].detach(), store["grad"]
            weights = grad.mean(dim=(2, 3), keepdim=True)
            maps.append(torch.relu((weights * activation).sum(dim=1)))
            store.clear()
    finally:
        handle.remove()
    return _upsample(torch.cat(maps), spec.tiling.patch_size)


def smoke_test(loaded: LoadedModel) -> bool:
    """One fixed input: the output must be a finite probability."""
    if loaded.module is None:
        return True
    size = loaded.spec.tiling.patch_size
    patch = np.full((size, size, 3), 200, dtype=np.uint8)
    probabilities, _ = score(loaded, [patch], 1, explain=False)
    return (
        len(probabilities) == 1
        and bool(np.isfinite(probabilities[0]))
        and (0.0 <= probabilities[0] <= 1.0)
    )
