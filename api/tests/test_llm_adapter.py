"""Groq adapter over a mocked httpx transport (no network)."""

from __future__ import annotations

import json
import logging

import httpx
import pytest

from app.adapters.llm import (
    ChatMessage,
    FakeLlmAdapter,
    GroqLlmAdapter,
    LlmError,
    LlmFailure,
    redact,
)
from app.core.config import Settings

KEY = "gsk_test_secret_value_123"
MESSAGES = [ChatMessage("system", "rules"), ChatMessage("user", "hello")]


def _ok(content: str = "Hi there.") -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def _settings(monkeypatch: pytest.MonkeyPatch, **env: str) -> Settings:
    monkeypatch.setenv("GROQ_API_KEY", KEY)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return Settings()


async def test_success_sends_openai_compatible_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok()

    adapter = GroqLlmAdapter(_settings(monkeypatch), transport=httpx.MockTransport(handler))
    result = await adapter.chat_completion(MESSAGES)

    assert result.content == "Hi there."
    assert result.model == "openai/gpt-oss-120b"
    request = seen[0]
    assert str(request.url) == "http://groq.invalid/openai/v1/chat/completions"
    assert request.headers["authorization"] == f"Bearer {KEY}"
    body = json.loads(request.content)
    assert body["model"] == "openai/gpt-oss-120b"
    assert body["messages"] == [
        {"role": "system", "content": "rules"},
        {"role": "user", "content": "hello"},
    ]
    assert body["stream"] is False
    assert body["reasoning_effort"] == "medium"
    assert body["include_reasoning"] is False


async def test_reasoning_params_omitted_when_effort_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        return _ok()

    settings = _settings(monkeypatch, GROQ_REASONING_EFFORT="", GROQ_MODEL="some/other-model")
    adapter = GroqLlmAdapter(settings, transport=httpx.MockTransport(handler))
    await adapter.chat_completion(MESSAGES)
    assert "reasoning_effort" not in seen[0]
    assert "include_reasoning" not in seen[0]
    assert seen[0]["model"] == "some/other-model"


async def test_one_retry_on_503_then_success(monkeypatch: pytest.MonkeyPatch) -> None:
    responses = [httpx.Response(503), _ok("second try")]
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return responses.pop(0)

    adapter = GroqLlmAdapter(_settings(monkeypatch), transport=httpx.MockTransport(handler))
    result = await adapter.chat_completion(MESSAGES)
    assert result.content == "second try"
    assert len(calls) == 2


async def test_timeout_after_retry_raises_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ReadTimeout("slow", request=request)

    adapter = GroqLlmAdapter(_settings(monkeypatch), transport=httpx.MockTransport(handler))
    with pytest.raises(LlmError) as info:
        await adapter.chat_completion(MESSAGES)
    assert info.value.failure is LlmFailure.TIMEOUT
    assert len(calls) == 2  # first try + one retry


async def test_401_is_not_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(401, json={"error": {"message": f"Invalid API Key {KEY}"}})

    adapter = GroqLlmAdapter(_settings(monkeypatch), transport=httpx.MockTransport(handler))
    with pytest.raises(LlmError) as info:
        await adapter.chat_completion(MESSAGES)
    assert info.value.failure is LlmFailure.REJECTED
    assert len(calls) == 1
    assert KEY not in str(info.value)


async def test_missing_key_never_calls_the_network() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("network must not be called without a key")

    adapter = GroqLlmAdapter(Settings(), transport=httpx.MockTransport(handler))
    assert not adapter.configured
    with pytest.raises(LlmError) as info:
        await adapter.chat_completion(MESSAGES)
    assert info.value.failure is LlmFailure.NO_KEY


async def test_empty_content_is_a_bad_response(monkeypatch: pytest.MonkeyPatch) -> None:
    adapter = GroqLlmAdapter(
        _settings(monkeypatch), transport=httpx.MockTransport(lambda r: _ok("   "))
    )
    with pytest.raises(LlmError) as info:
        await adapter.chat_completion(MESSAGES)
    assert info.value.failure is LlmFailure.BAD_RESPONSE


async def test_key_never_logged(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"cannot connect with {KEY}", request=request)

    adapter = GroqLlmAdapter(_settings(monkeypatch), transport=httpx.MockTransport(handler))
    with caplog.at_level(logging.DEBUG), pytest.raises(LlmError) as info:
        await adapter.chat_completion(MESSAGES)
    assert info.value.failure is LlmFailure.UNAVAILABLE
    logged = " ".join(f"{r.getMessage()} {r.__dict__}" for r in caplog.records)
    assert KEY not in logged
    assert KEY not in str(info.value)


def test_redact_and_settings_repr_hide_the_key(monkeypatch: pytest.MonkeyPatch) -> None:
    assert redact(f"token {KEY}", KEY) == "token [REDACTED]"
    assert redact("nothing", "") == "nothing"
    assert KEY not in repr(_settings(monkeypatch))


async def test_fake_adapter_replays_script_and_records_calls() -> None:
    fake = FakeLlmAdapter(replies=["one", LlmError(LlmFailure.TIMEOUT, "t"), "three"])
    assert (await fake.chat_completion(MESSAGES)).content == "one"
    with pytest.raises(LlmError):
        await fake.chat_completion(MESSAGES)
    assert (await fake.chat_completion(MESSAGES)).content == "three"
    assert len(fake.calls) == 3
