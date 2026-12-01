"""The inference use cases behind ``POST /internal/infer`` and ``POST /internal/models/load``.

One request is processed at a time (a lock): an 8 GB laptop cannot hold several models or
several images' activations at once. At most ``MAX_LOADED_MODELS`` models stay in memory; the
least recently used one is dropped before another is loaded.
"""

from __future__ import annotations

import gc
import logging
import math
import threading
import time
import uuid
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray
from oscc_ml.config import config_dir
from oscc_ml.preprocess import TilingParams, TilingResult, load_rgb, tile_image
from oscc_ml.preprocess.he_check import HECheckResult, HEProfile, check_he
from PIL import Image, UnidentifiedImageError

from inference_service import engine, explain
from inference_service.config import Settings
from inference_service.errors import NOT_HE_IMAGE, NOT_HE_IMAGE_MESSAGE, InferenceError
from inference_service.outcome import Outcome, map_outcome
from inference_service.registry import (
    CHECKPOINT_RELATIVE,
    DUMMY_TAG,
    ModelSpec,
    RegistryError,
    discover,
    dummy_spec,
    manifest_hashes,
    select_default,
    spec_from_run,
)
from inference_service.uris import resolve_local_uri

logger = logging.getLogger("inference.service")


def _ms(started: float) -> int:
    return round((time.perf_counter() - started) * 1000)


@dataclass
class Prediction:
    model_version_id: uuid.UUID
    oscc_probability: float
    outcome: Outcome
    explanation_map_uri: str | None
    inference_ms: int
    version_tag: str
    architecture: str
    decision_threshold: float
    inconclusive_margin: float
    patch_count: int
    tiling_mode: str
    he_check: dict[str, Any]
    model_load_ms: int | None
    explanation_ms: int | None


def he_check_dict(result: HECheckResult) -> dict[str, Any]:
    return {
        "passed": result.passed,
        "failed": list(result.failed),
        "features": {
            k: (float(v) if math.isfinite(float(v)) else None) for k, v in result.features.items()
        },
    }


class InferenceService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._lock = threading.Lock()
        self._loaded: OrderedDict[uuid.UUID, engine.LoadedModel] = OrderedDict()
        specs = [dummy_spec(), *discover(settings.model_checkpoint_dir, settings.model_runs_dir)]
        self._specs: dict[uuid.UUID, ModelSpec] = {s.model_version_id: s for s in specs}
        self.default = select_default(specs, settings.default_model)
        profile_path = settings.he_profile_path or (config_dir() / "he_profile.json")
        self.he_profile = HEProfile.load(profile_path)
        logger.info(
            "model registry ready",
            extra={
                "models": [s.version_tag for s in specs],
                "default_model": self.default.version_tag,
            },
        )

    # ---------------------------------------------------------------- registry
    @property
    def loaded_count(self) -> int:
        return len(self._loaded)

    def specs(self) -> list[ModelSpec]:
        return list(self._specs.values())

    def is_loaded(self, model_version_id: uuid.UUID) -> bool:
        return model_version_id in self._loaded

    def _spec(self, model_version_id: uuid.UUID) -> ModelSpec:
        spec = self._specs.get(model_version_id)
        if spec is None:
            raise InferenceError(
                404,
                "NOT_FOUND",
                "Unknown model version",
                {"model_version_id": str(model_version_id)},
            )
        return spec

    def _acquire(self, spec: ModelSpec) -> tuple[engine.LoadedModel, int | None]:
        cached = self._loaded.get(spec.model_version_id)
        if cached is not None:
            self._loaded.move_to_end(spec.model_version_id)
            return cached, None
        while len(self._loaded) >= self.settings.max_loaded_models:
            self._loaded.popitem(last=False)
            gc.collect()
        started = time.perf_counter()
        try:
            loaded = engine.load_model(spec)
        except engine.ModelLoadError as exc:
            logger.error("model load failed", extra={"model": spec.version_tag, "reason": str(exc)})
            raise InferenceError(
                503,
                "SERVICE_UNAVAILABLE",
                "The model could not be loaded",
                {"model_version_id": str(spec.model_version_id)},
            ) from exc
        self._loaded[spec.model_version_id] = loaded
        return loaded, _ms(started)

    # ---------------------------------------------------------------- image
    def _read_image(self, image_uri: str) -> NDArray[np.uint8]:
        path = resolve_local_uri(image_uri, self.settings.inference_upload_dir, "image_uri")
        if path.stat().st_size > self.settings.max_image_bytes:
            raise InferenceError(
                422, "VALIDATION_ERROR", "The image exceeds the size limit", {"field": "image_uri"}
            )
        try:
            with Image.open(path) as image:
                image.load()
                return load_rgb(image)
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
            raise InferenceError(
                422, "VALIDATION_ERROR", "The image cannot be decoded", {"field": "image_uri"}
            ) from exc

    def _explanation_path(self, spec: ModelSpec) -> Path | None:
        if self.settings.explanation_dir is None:
            return None
        return self.settings.explanation_dir / f"{uuid.uuid4().hex}_{spec.architecture}.png"

    # ---------------------------------------------------------------- use cases
    def infer(self, image_uri: str, model_version_ids: list[uuid.UUID]) -> list[Prediction]:
        """SD3 messages 21-28: preprocess, predict and aggregate, explain, per model."""
        specs = [self._spec(i) for i in model_version_ids] or [self.default]
        with self._lock:
            rgb = self._read_image(image_uri)
            he = check_he(rgb, self.he_profile)
            he_out = he_check_dict(he)
            if not he.passed:
                raise InferenceError(422, NOT_HE_IMAGE, NOT_HE_IMAGE_MESSAGE, he_out)
            tilings: dict[TilingParams, tuple[TilingResult, int]] = {}
            return [self._predict(spec, rgb, he_out, tilings) for spec in specs]

    def _predict(
        self,
        spec: ModelSpec,
        rgb: NDArray[np.uint8],
        he_out: dict[str, Any],
        tilings: dict[TilingParams, tuple[TilingResult, int]],
    ) -> Prediction:
        loaded, load_ms = self._acquire(spec)
        if spec.tiling not in tilings:
            tile_started = time.perf_counter()
            tilings[spec.tiling] = (tile_image(rgb, spec.tiling), _ms(tile_started))
        tiles, tiling_ms = tilings[spec.tiling]
        explain_path = self._explanation_path(spec)
        started = time.perf_counter()
        patch_probabilities, maps = engine.score(
            loaded, tiles.patches, self.settings.inference_batch_size, explain_path is not None
        )
        probability = engine.image_probability(patch_probabilities)
        # server-side time for this model: tiling (shared across models) + scoring
        inference_ms = tiling_ms + _ms(started)
        explanation_uri: str | None = None
        explanation_ms: int | None = None
        if explain_path is not None and not spec.is_dummy:
            explain_started = time.perf_counter()
            rollout = maps is not None
            if maps is None:
                maps = engine.gradcam(loaded, tiles.patches, self.settings.explain_batch_size)
            if maps is not None:
                heat = explain.stitch(maps, tiles.coords, tiles.mode, rgb.shape[:2], robust=rollout)
                explanation_uri = explain.save_overlay(rgb, heat, explain_path).as_uri()
            explanation_ms = _ms(explain_started)
        return Prediction(
            model_version_id=spec.model_version_id,
            oscc_probability=probability,
            outcome=map_outcome(probability, spec.decision_threshold, spec.inconclusive_margin),
            explanation_map_uri=explanation_uri,
            inference_ms=inference_ms,
            version_tag=spec.version_tag,
            architecture=spec.architecture,
            decision_threshold=spec.decision_threshold,
            inconclusive_margin=spec.inconclusive_margin,
            patch_count=len(tiles.patches),
            tiling_mode=tiles.mode,
            he_check=he_out,
            model_load_ms=load_ms,
            explanation_ms=explanation_ms,
        )

    def load(self, model_version_id: uuid.UUID, weights_uri: str) -> tuple[bool, bool]:
        """SD9 message 19: register ``weights_uri`` under ``model_version_id``, load it and run
        the smoke test. Returns (loaded, smoke_test_passed)."""
        with self._lock:
            if weights_uri == DUMMY_TAG:
                spec = dummy_spec().with_id(model_version_id)
            else:
                spec_or_none = self._spec_for_weights(weights_uri)
                if spec_or_none is None:
                    return False, False
                spec = spec_or_none.with_id(model_version_id)
            self._loaded.pop(model_version_id, None)
            try:
                loaded, _ = self._acquire(spec)
            except InferenceError:
                return False, False
            passed = engine.smoke_test(loaded)
            if not passed:
                self._loaded.pop(model_version_id, None)
                return True, False
            self._specs[model_version_id] = spec
            return True, True

    def _spec_for_weights(self, weights_uri: str) -> ModelSpec | None:
        root = self.settings.model_checkpoint_dir
        try:
            path = resolve_local_uri(weights_uri, root, "weights_uri")
        except InferenceError as exc:
            if exc.status_code == 404:
                return None
            raise
        assert root is not None  # noqa: S101 (resolve_local_uri raised otherwise)
        relative = path.relative_to(root.resolve())
        runs_dir = self.settings.model_runs_dir
        if runs_dir is None or relative.parts[1:] != CHECKPOINT_RELATIVE.parts:
            return None
        run = relative.parts[0]
        try:
            return spec_from_run(
                runs_dir / run, path, manifest_hashes(root.resolve()).get(relative.as_posix())
            )
        except RegistryError as exc:
            logger.warning("weights_uri not servable", extra={"reason": str(exc)})
            return None
