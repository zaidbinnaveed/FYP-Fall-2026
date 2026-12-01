"""Model registry built from files only (the service has no database).

A model version is a completed training run: ``<MODEL_RUNS_DIR>/<run>/`` (``run_info.json``,
``config.resolved.yaml``, ``evaluation.json``) plus its checkpoint
``<MODEL_CHECKPOINT_DIR>/<run>/checkpoints/best.pt``. tau and the margin come from that run's
``evaluation.json`` (written by ``oscc-ml evaluate``); tiling and normalisation from its resolved
config, so serving uses exactly the training settings. If ``MANIFEST.json`` (from
``oscc-ml pack-results``) sits in the checkpoint folder, each checkpoint's SHA-256 is checked
against it before loading.

``model_version_id`` is a UUID derived from the run name (UUIDv5), so it is stable across
restarts. ``POST /internal/models/load`` can register a run under the API's own UUID instead.
``dummy-v0`` is always present: CI and the development stack run without real weights.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import yaml
from oscc_ml.catalog import ALL_ARCHITECTURES, FAMILY, is_synthetic
from oscc_ml.config import ResolvedConfig, Tiling, load_protocol
from oscc_ml.preprocess import IMAGENET_MEAN, IMAGENET_STD, TilingParams
from oscc_ml.report.selection import rank

NAMESPACE = uuid.UUID("c4fef584-1655-40b3-ae25-dc0b9c02fc23")
DUMMY_TAG = "dummy-v0"
DUMMY_ARCHITECTURE = "dummy"
# The dummy model is not a trained model; its threshold and margin are fixed placeholders that
# only exercise the outcome mapping.
DUMMY_THRESHOLD = 0.5
DUMMY_MARGIN = 0.05
CHECKPOINT_RELATIVE = Path("checkpoints") / "best.pt"
MANIFEST = "MANIFEST.json"

Triple = tuple[float, float, float]


class RegistryError(ValueError):
    """A run folder or the configuration cannot describe a usable model version."""


def model_version_id_for(version_tag: str) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, version_tag)


@dataclass(frozen=True)
class ModelSpec:
    model_version_id: uuid.UUID
    version_tag: str
    architecture: str
    family: str
    decision_threshold: float
    inconclusive_margin: float
    tiling: TilingParams
    mean: Triple
    std: Triple
    checkpoint: Path | None = None
    checkpoint_sha256: str | None = None
    test_auc_roc: float | None = None
    test_recall: float | None = None

    @property
    def is_dummy(self) -> bool:
        return self.architecture == DUMMY_ARCHITECTURE

    def with_id(self, model_version_id: uuid.UUID) -> ModelSpec:
        return replace(self, model_version_id=model_version_id)


def tiling_params(tiling: Tiling) -> TilingParams:
    return TilingParams(
        patch_size=tiling.patch_size,
        resize_if_both_sides_below=tiling.resize_if_both_sides_below,
        min_tissue_fraction=tiling.min_tissue_fraction,
        max_patches_per_image=tiling.max_patches_per_image,
        max_tissue_threshold=tiling.max_tissue_threshold,
    )


def dummy_spec() -> ModelSpec:
    return ModelSpec(
        model_version_id=model_version_id_for(DUMMY_TAG),
        version_tag=DUMMY_TAG,
        architecture=DUMMY_ARCHITECTURE,
        family=DUMMY_ARCHITECTURE,
        decision_threshold=DUMMY_THRESHOLD,
        inconclusive_margin=DUMMY_MARGIN,
        tiling=tiling_params(load_protocol().data.tiling),
        mean=IMAGENET_MEAN,
        std=IMAGENET_STD,
    )


def _read_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text("utf-8"))
    if not isinstance(data, dict):
        raise RegistryError(f"{path} must contain a JSON object")
    return data


def manifest_hashes(checkpoint_dir: Path) -> dict[str, str]:
    """``<run>/checkpoints/best.pt`` -> SHA-256 from ``MANIFEST.json`` (empty if absent)."""
    path = checkpoint_dir / MANIFEST
    if not path.is_file():
        return {}
    return {str(f["path"]): str(f["sha256"]) for f in _read_json(path).get("files", [])}


def _triple(values: Sequence[float]) -> Triple:
    if len(values) != 3:
        raise RegistryError(f"expected 3 normalisation values, got {values}")
    return (float(values[0]), float(values[1]), float(values[2]))


def spec_from_run(
    run_dir: Path, checkpoint: Path, checkpoint_sha256: str | None = None
) -> ModelSpec:
    """A model version from a completed, evaluated, non-synthetic training run."""
    info_path, eval_path = run_dir / "run_info.json", run_dir / "evaluation.json"
    config_path = run_dir / "config.resolved.yaml"
    for path in (info_path, eval_path, config_path):
        if not path.is_file():
            raise RegistryError(f"{run_dir.name}: {path.name} missing")
    info = _read_json(info_path)
    architecture = str(info.get("architecture"))
    if info.get("purpose") != "train" or info.get("status") != "completed":
        raise RegistryError(f"{run_dir.name}: not a completed training run")
    if architecture not in ALL_ARCHITECTURES:
        raise RegistryError(f"{run_dir.name}: {architecture!r} is not an image model")
    if info.get("smoke") or is_synthetic(str(info.get("dataset_version", ""))):
        raise RegistryError(f"{run_dir.name}: smoke or synthetic run, not servable")
    if not checkpoint.is_file():
        raise RegistryError(f"{run_dir.name}: checkpoint {checkpoint} missing")
    evaluation = _read_json(eval_path)
    config = ResolvedConfig.model_validate(yaml.safe_load(config_path.read_text("utf-8")))
    norm = config.protocol.data.normalization
    test = evaluation.get("test", {})
    return ModelSpec(
        model_version_id=model_version_id_for(run_dir.name),
        version_tag=run_dir.name,
        architecture=architecture,
        family=FAMILY[architecture],
        decision_threshold=float(evaluation["threshold"]["threshold"]),
        inconclusive_margin=float(evaluation["inconclusive_margin"]),
        tiling=tiling_params(config.protocol.data.tiling),
        mean=_triple(norm.mean),
        std=_triple(norm.std),
        checkpoint=checkpoint,
        checkpoint_sha256=checkpoint_sha256,
        test_auc_roc=_estimate(test.get("auc_roc")),
        test_recall=_estimate(test.get("recall")),
    )


def _estimate(entry: Any) -> float | None:
    if isinstance(entry, dict) and entry.get("estimate") is not None:
        return float(entry["estimate"])
    return None


def discover(checkpoint_dir: Path | None, runs_dir: Path | None) -> list[ModelSpec]:
    """Every servable run that has both a run folder and a checkpoint, in run-name order."""
    if checkpoint_dir is None or runs_dir is None:
        return []
    hashes = manifest_hashes(checkpoint_dir)
    specs: list[ModelSpec] = []
    for info_path in sorted(runs_dir.glob("*/run_info.json")):
        run_dir = info_path.parent
        checkpoint = checkpoint_dir / run_dir.name / CHECKPOINT_RELATIVE
        if not checkpoint.is_file():
            continue
        try:
            specs.append(
                spec_from_run(
                    run_dir,
                    checkpoint,
                    hashes.get(f"{run_dir.name}/{CHECKPOINT_RELATIVE.as_posix()}"),
                )
            )
        except RegistryError:
            continue
    return specs


def select_default(specs: list[ModelSpec], wanted: str | None) -> ModelSpec:
    """``wanted`` (run name, architecture or model_version_id) or else the SDS rule: highest test
    AUC-ROC, recall as tie-breaker (``oscc_ml.report.selection.rank``). Dummy if nothing real."""
    if wanted:
        for spec in specs:
            if wanted in (spec.version_tag, spec.architecture, str(spec.model_version_id)):
                return spec
        raise RegistryError(f"DEFAULT_MODEL {wanted!r} matches no available model")
    real = [s for s in specs if not s.is_dummy and s.test_auc_roc is not None]
    if not real:
        return next(s for s in specs if s.is_dummy)
    evaluations = {
        s.version_tag: {
            "test": {
                "auc_roc": {"estimate": s.test_auc_roc},
                "recall": {"estimate": s.test_recall},
            }
        }
        for s in real
    }
    best = rank(evaluations)[0]
    return next(s for s in real if s.version_tag == best)
