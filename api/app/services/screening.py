from __future__ import annotations

import asyncio
import hashlib
import hmac
import logging
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal
from urllib.parse import unquote, urlparse

from app.adapters.inference import InferenceAdapter, InferenceFailure
from app.core.errors import AppError
from app.core.time import utc_now

logger = logging.getLogger("app.services.screening")

ACCEPTED_TYPES: dict[str, str] = {"image/jpeg": ".jpg", "image/png": ".png", "image/tiff": ".tif"}
MAGIC: dict[str, tuple[bytes, ...]] = {
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/tiff": (b"II*\x00", b"MM\x00*"),
}
Status = Literal["queued", "processing", "completed", "failed"]


@dataclass
class ScreeningRecord:
    screening_id: str
    user_id: str
    mode: str
    status: Status
    created_at: str
    model_version_ids: list[str]
    image_path: Path
    predictions: list[dict[str, Any]] = field(default_factory=list)
    error: dict[str, Any] | None = None
    completed_at: str | None = None


class ExplanationSigner:
    def __init__(self, secret: bytes, ttl_seconds: int) -> None:
        self._secret = secret
        self._ttl = ttl_seconds

    def sign(self, name: str, now: float | None = None) -> tuple[int, str]:
        expires = int((now if now is not None else time.time()) + self._ttl)
        return expires, self._mac(name, expires)

    def verify(self, name: str, expires: int, signature: str, now: float | None = None) -> bool:
        if expires < int(now if now is not None else time.time()):
            return False
        return hmac.compare_digest(self._mac(name, expires), signature)

    def _mac(self, name: str, expires: int) -> str:
        return hmac.new(self._secret, f"{name}:{expires}".encode(), hashlib.sha256).hexdigest()


def sniff_type(data: bytes, declared: str | None) -> str | None:
    for content_type, signatures in MAGIC.items():
        if any(data.startswith(sig) for sig in signatures):
            return (
                content_type
                if declared in (None, "", content_type, "application/octet-stream")
                else None
            )
    return None


class ScreeningService:
    def __init__(
        self,
        inference: InferenceAdapter,
        upload_dir: Path,
        explanation_dir: Path | None,
        max_bytes: int,
        signer: ExplanationSigner,
    ) -> None:
        self._inference = inference
        self._upload_dir = upload_dir
        self._explanation_dir = explanation_dir
        self.max_bytes = max_bytes
        self._signer = signer
        self._records: dict[str, ScreeningRecord] = {}
        self._tasks: set[asyncio.Task[None]] = set()

    async def list_models(self) -> list[dict[str, Any]]:
        try:
            models = await self._inference.models()
            selected = next(
                (
                    model
                    for model in models
                    if model.get("architecture") == "vit_b_16" and model.get("is_default") is True
                ),
                None,
            )
            return [selected] if selected is not None else []
        except InferenceFailure as exc:
            raise AppError(exc.status_code, exc.error_code, exc.message, exc.details) from exc

    async def submit(
        self,
        user_id: str,
        data: bytes,
        declared_type: str | None,
        mode: str,
        model_version_id: str | None,
    ) -> ScreeningRecord:
        if len(data) == 0:
            raise AppError(422, "VALIDATION_ERROR", "The uploaded file is empty.")
        if len(data) > self.max_bytes:
            raise AppError(
                422,
                "FILE_TOO_LARGE",
                "The image is larger than the 20 MB limit.",
                {"max_bytes": self.max_bytes},
            )
        content_type = sniff_type(data, declared_type)
        if content_type is None:
            raise AppError(
                422,
                "UNSUPPORTED_FILE_TYPE",
                "Choose a JPEG, PNG or TIFF image.",
                {"accepted": list(ACCEPTED_TYPES)},
            )
        available = await self.list_models()
        if not available:
            raise AppError(503, "SERVICE_UNAVAILABLE", "The screening model is unavailable.")
        selected_id = available[0]["model_version_id"]
        if model_version_id is not None and model_version_id != selected_id:
            raise AppError(422, "VALIDATION_ERROR", "Screening uses the selected ViT-B/16 model.")
        self._upload_dir.mkdir(parents=True, exist_ok=True)
        screening_id = str(uuid.uuid4())
        path = self._upload_dir / f"{screening_id}{ACCEPTED_TYPES[content_type]}"
        path.write_bytes(data)
        record = ScreeningRecord(
            screening_id=screening_id,
            user_id=user_id,
            mode=mode,
            status="queued",
            created_at=utc_now().isoformat(),
            model_version_ids=[selected_id],
            image_path=path,
        )
        self._records[screening_id] = record
        task = asyncio.create_task(self._process(record))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return record

    async def _process(self, record: ScreeningRecord) -> None:
        record.status = "processing"
        try:
            predictions = await self._inference.infer(
                record.image_path.resolve().as_uri(), record.model_version_ids
            )
            record.predictions = [self._public_prediction(p) for p in predictions]
            record.status = "completed"
        except InferenceFailure as exc:
            record.status = "failed"
            record.error = {
                "error_code": exc.error_code,
                "message": exc.message,
                "details": exc.details,
            }
        except Exception:
            logger.exception("screening failed", extra={"screening_id": record.screening_id})
            record.status = "failed"
            record.error = {
                "error_code": "INFERENCE_FAILED",
                "message": "The screening could not be completed.",
                "details": None,
            }
        finally:
            record.completed_at = utc_now().isoformat()

    def _public_prediction(self, prediction: dict[str, Any]) -> dict[str, Any]:
        out = {k: v for k, v in prediction.items() if k != "explanation_map_uri"}
        out["explanation_url"] = self._explanation_url(prediction.get("explanation_map_uri"))
        return out

    def _explanation_url(self, uri: Any) -> str | None:
        if not isinstance(uri, str) or self._explanation_dir is None:
            return None
        parsed = urlparse(uri)
        raw = unquote(parsed.path)
        if len(raw) > 2 and raw[0] == "/" and raw[2] == ":":
            raw = raw[1:]
        path = Path(raw)
        try:
            path.resolve().relative_to(self._explanation_dir.resolve())
        except ValueError:
            return None
        expires, signature = self._signer.sign(path.name)
        return (
            f"/api/v1/screenings/explanations/{path.name}?expires={expires}&signature={signature}"
        )

    def explanation_file(self, name: str, expires: int, signature: str) -> Path:
        if self._explanation_dir is None or "/" in name or "\\" in name or ".." in name:
            raise AppError(404, "NOT_FOUND", "Explanation map not found.")
        if not self._signer.verify(name, expires, signature):
            raise AppError(
                403, "LINK_EXPIRED", "This explanation link has expired. Reload the result."
            )
        path = self._explanation_dir / name
        if not path.is_file():
            raise AppError(404, "NOT_FOUND", "Explanation map not found.")
        return path

    def get(self, screening_id: str, user_id: str) -> ScreeningRecord:
        record = self._records.get(screening_id)
        if record is None or record.user_id != user_id:
            raise AppError(404, "NOT_FOUND", "Screening not found.")
        return record
