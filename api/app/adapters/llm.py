"""LLM provider adapter (SDS: external LLM API behind an adapter; SD6 msg 34 ``chat_completion``).

``LlmAdapter`` is the interface the assistant service depends on. ``GroqLlmAdapter`` calls Groq's
OpenAI-compatible chat completions endpoint with plain httpx (no SDK). ``FakeLlmAdapter`` is a
scripted stand-in for tests and offline demos.

The whole reply is returned in one piece (no provider streaming) so the output check can run on
the FULL reply before anything reaches the client (CLAUDE.md safety rule).

The API key is never logged and never appears in an exception message: every text that leaves
this module passes through :func:`redact`.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Literal, Protocol

import httpx

from app.core.config import Settings

logger = logging.getLogger("app.adapters.llm")

Role = Literal["system", "user", "assistant"]

_REDACTED = "[REDACTED]"


@dataclass(frozen=True)
class ChatMessage:
    role: Role
    content: str


@dataclass(frozen=True)
class LlmResult:
    content: str
    model: str
    latency_ms: int


class LlmFailure(StrEnum):
    NO_KEY = "no_key"
    TIMEOUT = "timeout"
    UNAVAILABLE = "unavailable"  # connection error, 429 or 5xx after the retry
    REJECTED = "rejected"  # other 4xx (bad key, bad request): not retried
    BAD_RESPONSE = "bad_response"


class LlmError(Exception):
    """The provider could not produce a reply. The message never contains the API key."""

    def __init__(self, failure: LlmFailure, message: str) -> None:
        super().__init__(message)
        self.failure = failure


class LlmAdapter(Protocol):
    @property
    def model(self) -> str: ...

    async def chat_completion(self, messages: Sequence[ChatMessage]) -> LlmResult: ...


def redact(text: str, secret: str) -> str:
    """Replace every occurrence of ``secret`` in ``text`` (no-op for an empty secret)."""
    return text.replace(secret, _REDACTED) if secret else text


_RETRYABLE_STATUS = frozenset({408, 409, 429, 500, 502, 503, 504})


class GroqLlmAdapter:
    """Groq chat completions over httpx with a timeout and bounded retries with back-off."""

    def __init__(
        self,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._api_key = settings.groq_api_key.get_secret_value().strip()
        self._model = settings.groq_model
        self._url = settings.groq_base_url.rstrip("/") + "/chat/completions"
        self._timeout = settings.groq_timeout_seconds
        self._max_retries = settings.groq_max_retries
        self._backoff = settings.groq_retry_backoff_seconds
        self._max_tokens = settings.groq_max_completion_tokens
        self._reasoning_effort = settings.groq_reasoning_effort
        self._transport = transport

    @property
    def model(self) -> str:
        return self._model

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    def _payload(self, messages: Sequence[ChatMessage]) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": 0.2,
            "max_completion_tokens": self._max_tokens,
            "stream": False,
        }
        if self._reasoning_effort:
            # gpt-oss: keep the reasoning trace out of the response entirely.
            payload["reasoning_effort"] = self._reasoning_effort
            payload["include_reasoning"] = False
        return payload

    async def chat_completion(self, messages: Sequence[ChatMessage]) -> LlmResult:
        if not self._api_key:
            raise LlmError(LlmFailure.NO_KEY, "GROQ_API_KEY is not configured")
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        payload = self._payload(messages)
        started = time.perf_counter()
        last_error: LlmError | None = None
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout), transport=self._transport
        ) as client:
            for attempt in range(self._max_retries + 1):
                if attempt:
                    await asyncio.sleep(self._backoff * (2 ** (attempt - 1)))
                try:
                    response = await client.post(self._url, json=payload, headers=headers)
                except httpx.TimeoutException:
                    last_error = LlmError(LlmFailure.TIMEOUT, "LLM request timed out")
                    self._log_failure(attempt, last_error, None)
                    continue
                except httpx.HTTPError as exc:
                    last_error = LlmError(
                        LlmFailure.UNAVAILABLE,
                        redact(f"LLM connection error: {type(exc).__name__}", self._api_key),
                    )
                    self._log_failure(attempt, last_error, None)
                    continue
                if response.status_code in _RETRYABLE_STATUS:
                    last_error = LlmError(
                        LlmFailure.UNAVAILABLE, f"LLM provider returned {response.status_code}"
                    )
                    self._log_failure(attempt, last_error, response.status_code)
                    continue
                if response.status_code >= 400:
                    error = LlmError(
                        LlmFailure.REJECTED, f"LLM provider returned {response.status_code}"
                    )
                    self._log_failure(attempt, error, response.status_code)
                    raise error
                content = self._extract_content(response)
                latency_ms = int((time.perf_counter() - started) * 1000)
                return LlmResult(content=content, model=self._model, latency_ms=latency_ms)
        assert last_error is not None  # noqa: S101 - the loop runs at least once
        raise last_error

    def _extract_content(self, response: httpx.Response) -> str:
        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LlmError(LlmFailure.BAD_RESPONSE, "LLM response had no message content") from exc
        if not isinstance(content, str) or not content.strip():
            raise LlmError(LlmFailure.BAD_RESPONSE, "LLM response had no message content")
        return content

    def _log_failure(self, attempt: int, error: LlmError, status: int | None) -> None:
        logger.warning(
            "llm call failed",
            extra={
                "provider": "groq",
                "model": self._model,
                "attempt": attempt + 1,
                "failure": error.failure.value,
                "status_code": status,
                "detail": redact(str(error), self._api_key),
            },
        )


@dataclass
class FakeLlmAdapter:
    """Scripted adapter: returns ``replies`` in order (an exception entry is raised instead)."""

    replies: list[str | LlmError] = field(default_factory=lambda: ["Fake reply."])
    model: str = "fake-llm"
    calls: list[list[ChatMessage]] = field(default_factory=list)

    async def chat_completion(self, messages: Sequence[ChatMessage]) -> LlmResult:
        self.calls.append(list(messages))
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(reply, LlmError):
            raise reply
        return LlmResult(content=reply, model=self.model, latency_ms=0)
