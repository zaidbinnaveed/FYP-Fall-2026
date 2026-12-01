from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

import httpx


@dataclass(frozen=True)
class InferenceFailure(Exception):
    status_code: int
    error_code: str
    message: str
    details: Any = None


class InferenceAdapter(Protocol):
    async def infer(self, image_uri: str, model_version_ids: list[str]) -> list[dict[str, Any]]: ...

    async def models(self) -> list[dict[str, Any]]: ...


class HttpInferenceAdapter:
    def __init__(
        self, base_url: str, timeout_seconds: float, request_id: str | None = None
    ) -> None:
        self._base = base_url.rstrip("/")
        self._timeout = timeout_seconds

    async def _call(self, method: str, path: str, json: Any = None) -> Any:
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(self._timeout)) as client:
                response = await client.request(method, f"{self._base}{path}", json=json)
        except httpx.TimeoutException as exc:
            raise InferenceFailure(
                504, "INFERENCE_TIMEOUT", "The model took too long to answer."
            ) from exc
        except httpx.HTTPError as exc:
            raise InferenceFailure(
                503, "SERVICE_UNAVAILABLE", "The inference service is not reachable."
            ) from exc
        if response.status_code >= 400:
            try:
                body = response.json()
            except ValueError:
                body = {}
            raise InferenceFailure(
                response.status_code,
                str(body.get("error_code", "INFERENCE_FAILED")),
                str(body.get("message", "The inference service returned an error.")),
                body.get("details"),
            )
        return response.json()

    async def infer(self, image_uri: str, model_version_ids: list[str]) -> list[dict[str, Any]]:
        result = await self._call(
            "POST",
            "/internal/infer",
            {"image_uri": image_uri, "model_version_ids": model_version_ids},
        )
        return list(result)

    async def models(self) -> list[dict[str, Any]]:
        return list(await self._call("GET", "/internal/models"))
