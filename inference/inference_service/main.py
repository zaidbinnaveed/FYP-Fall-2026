"""Inference service application factory.

Endpoints (SDS Appendix B, internal network only):

* ``POST /internal/infer`` {image_uri, model_version_ids} -> 200 [{model_version_id,
  oscc_probability, outcome, explanation_map_uri, inference_ms, ...}]
* ``POST /internal/models/load`` {model_version_id, weights_uri} -> 200 {loaded,
  smoke_test_passed}
* ``GET /internal/models``: the registry (not in the SDS; lets the API and the local demo find the
  model_version_ids, thresholds and the default model).
"""

from __future__ import annotations

import uuid

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from inference_service import __version__
from inference_service.config import Settings
from inference_service.observability import configure_logging, install
from inference_service.outcome import Outcome
from inference_service.service import InferenceService

__all__ = ["Settings", "create_app"]


class InferRequest(BaseModel):
    image_uri: str = Field(min_length=1, max_length=2048)
    # Empty list: the default model (SDS rule or DEFAULT_MODEL).
    model_version_ids: list[uuid.UUID] = Field(default_factory=list, max_length=8)


class HECheckOut(BaseModel):
    passed: bool
    failed: list[str]
    features: dict[str, float | None]


class PredictionOut(BaseModel):
    # SDS fields
    model_version_id: uuid.UUID
    oscc_probability: float
    outcome: Outcome
    explanation_map_uri: str | None
    inference_ms: int
    # extra fields for the result view (names follow the SDS model_versions columns)
    version_tag: str
    architecture: str
    decision_threshold: float
    inconclusive_margin: float
    patch_count: int
    tiling_mode: str
    he_check: HECheckOut
    model_load_ms: int | None
    explanation_ms: int | None


class LoadRequest(BaseModel):
    model_version_id: uuid.UUID
    weights_uri: str = Field(min_length=1, max_length=2048)


class LoadResponse(BaseModel):
    loaded: bool
    smoke_test_passed: bool


class ModelOut(BaseModel):
    model_version_id: uuid.UUID
    version_tag: str
    architecture: str
    family: str
    decision_threshold: float
    inconclusive_margin: float
    test_auc_roc: float | None
    test_recall: float | None
    is_default: bool
    loaded: bool


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    configure_logging(settings.log_level)
    service = InferenceService(settings)
    app = FastAPI(
        title="OSCC Inference Service (internal)",
        version=__version__,
        docs_url="/internal/docs",
        openapi_url="/internal/openapi.json",
        redoc_url=None,
    )
    app.state.service = service
    install(app)

    @app.get("/healthz", tags=["infrastructure"])
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", tags=["infrastructure"])
    async def readyz() -> dict[str, object]:
        # Stateless; models load lazily, so ready means the process can serve requests.
        return {"status": "ready", "models_loaded": service.loaded_count}

    @app.post("/internal/infer", tags=["inference"], response_model=list[PredictionOut])
    async def infer(body: InferRequest) -> list[PredictionOut]:
        predictions = await run_in_threadpool(service.infer, body.image_uri, body.model_version_ids)
        return [PredictionOut.model_validate(p, from_attributes=True) for p in predictions]

    @app.post("/internal/models/load", tags=["inference"], response_model=LoadResponse)
    async def load_model(body: LoadRequest) -> LoadResponse:
        loaded, passed = await run_in_threadpool(
            service.load, body.model_version_id, body.weights_uri
        )
        return LoadResponse(loaded=loaded, smoke_test_passed=passed)

    @app.get("/internal/models", tags=["inference"], response_model=list[ModelOut])
    async def list_models() -> list[ModelOut]:
        return [
            ModelOut(
                model_version_id=s.model_version_id,
                version_tag=s.version_tag,
                architecture=s.architecture,
                family=s.family,
                decision_threshold=s.decision_threshold,
                inconclusive_margin=s.inconclusive_margin,
                test_auc_roc=s.test_auc_roc,
                test_recall=s.test_recall,
                is_default=s.model_version_id == service.default.model_version_id,
                loaded=service.is_loaded(s.model_version_id),
            )
            for s in service.specs()
        ]

    return app
