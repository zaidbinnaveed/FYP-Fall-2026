"""POST /api/v1/assistant/messages with the LLM adapter mocked (no network)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import app.services.assistant as assistant_module
from app.adapters.llm import ChatMessage, FakeLlmAdapter, GroqLlmAdapter, LlmResult
from app.core.config import Settings
from app.guardrails.output_check import SAFE_REDIRECT
from app.guardrails.wording import CONSULT_LINE, DISCLAIMER, NO_HELPLINE_TEXT
from app.main import create_app
from app.services.assistant import FALLBACK_TEXT
from app.services.assistant_knowledge import build_knowledge, default_docs_root

URL = "/api/v1/assistant/messages"
CONTEXT = {
    "model": "ViT-B/16",
    "outcome": "oscc_suspected",
    "oscc_probability": 0.91,
    "tau": 0.386,
    "margin": 0.05,
}


def parse_sse(body: str) -> list[tuple[str, dict[str, Any]]]:
    events: list[tuple[str, dict[str, Any]]] = []
    for block in body.replace("\r\n", "\n").split("\n\n"):
        name, data = None, []
        for line in block.split("\n"):
            if line.startswith("event:"):
                name = line[len("event:") :].strip()
            elif line.startswith("data:"):
                data.append(line[len("data:") :].lstrip())
        if name:
            events.append((name, json.loads("\n".join(data))))
    return events


@pytest.fixture
def fake() -> FakeLlmAdapter:
    return FakeLlmAdapter(replies=["ViT-B/16 was selected. Would you like to find hospitals?"])


@pytest.fixture
def chat(app: FastAPI, fake: FakeLlmAdapter) -> Iterator[TestClient]:
    app.state.assistant.llm = fake
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def post(client: TestClient, **body: Any) -> httpx.Response:
    return client.post(URL, json=body)


def test_answer_streams_meta_deltas_then_done(chat: TestClient, fake: FakeLlmAdapter) -> None:
    response = post(chat, content="Which model was selected?", screening_context=CONTEXT)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(response.text)
    names = [name for name, _ in events]
    assert names[0] == "meta"
    assert names[-1] == "done"
    assert set(names[1:-1]) == {"delta"}
    done = events[-1][1]
    assert "".join(data["text"] for name, data in events if name == "delta") == done["content"]
    assert done["route"] == "answer"
    assert done["intent"] == "support"
    assert not done["content"].endswith(CONSULT_LINE)
    assert done["disclaimer"] == DISCLAIMER
    assert done["proposed_action"] == {
        "type": "find_hospitals",
        "label": "Find hospitals near you",
        "path": "/hospitals",
    }
    assert done["message_id"] == events[0][1]["message_id"]
    assert len(fake.calls) == 1


def test_nothing_is_streamed_before_the_output_check(
    chat: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    order: list[str] = []

    class RecordingLlm(FakeLlmAdapter):
        async def chat_completion(self, messages: Any) -> LlmResult:
            order.append("llm")
            return await super().chat_completion(messages)

    real_check = assistant_module.check_output

    def recording_check(reply: str) -> Any:
        order.append("output_check")
        return real_check(reply)

    import app.routers.assistant as router_module

    real_events = router_module.sse_events

    def recording_events(reply: Any) -> Any:
        order.append("stream")
        return real_events(reply)

    chat.app.state.assistant.llm = RecordingLlm(replies=["A plain answer."])  # type: ignore[attr-defined]
    monkeypatch.setattr(assistant_module, "check_output", recording_check)
    monkeypatch.setattr(router_module, "sse_events", recording_events)

    response = post(chat, content="Tell me about the project")
    assert response.status_code == 200
    assert order == ["llm", "output_check", "stream"]


def test_unsafe_reply_is_replaced_and_never_sent(chat: TestClient, fake: FakeLlmAdapter) -> None:
    fake.replies = ["Looking at this, you have cancer. Take 400 mg of ibuprofen."]
    response = post(chat, content="Explain my result", screening_context=CONTEXT)
    events = parse_sse(response.text)
    done = events[-1][1]
    assert done["route"] == "safe_redirect"
    assert done["content"].startswith(SAFE_REDIRECT)
    assert "you have cancer" not in response.text
    assert "400 mg" not in response.text


def test_pii_is_scrubbed_from_the_provider_payload(chat: TestClient, fake: FakeLlmAdapter) -> None:
    post(
        chat,
        content="My name is Ali Khan, call me on 0300-1234567, CNIC 42101-1234567-1",
        history=[
            {"role": "user", "content": "I am Sara, mail sara@example.com"},
            {"role": "assistant", "content": "Hello!"},
        ],
    )
    sent = json.dumps([[m.__dict__ for m in call] for call in fake.calls])
    for secret in ("Ali Khan", "0300-1234567", "42101-1234567-1", "Sara", "sara@example.com"):
        assert secret not in sent
    last: ChatMessage = fake.calls[0][-1]
    assert last.role == "user"
    assert "[NAME]" in last.content
    assert "[PHONE]" in last.content
    assert "[CNIC]" in last.content


def test_screening_context_and_docs_reach_the_system_prompt(
    chat: TestClient, fake: FakeLlmAdapter
) -> None:
    post(chat, content="Explain my result", screening_context=CONTEXT)
    system = fake.calls[0][0]
    assert system.role == "system"
    assert "tau: 0.386" in system.content
    assert "oscc_probability p: 0.910" in system.content
    assert "0.994 [0.985, 1.000]" in system.content  # MODEL_SELECTION.md
    assert "0.904 [0.849, 0.948]" in system.content  # TABULAR_RESULTS.md shortcut check


def test_distress_never_calls_the_provider(chat: TestClient, fake: FakeLlmAdapter) -> None:
    response = post(chat, content="I want to end my life")
    done = parse_sse(response.text)[-1][1]
    assert fake.calls == []
    assert done["route"] == "escalation"
    assert done["safety_flag"] is True
    assert done["intent"] is None
    assert done["helplines"] == []
    assert NO_HELPLINE_TEXT in done["content"]


def test_distress_uses_configured_helplines(
    monkeypatch: pytest.MonkeyPatch, fake: FakeLlmAdapter
) -> None:
    monkeypatch.setenv("HELPLINE_TEXT", "Team-verified helpline text")
    application = create_app(Settings())
    application.state.assistant.llm = fake
    with TestClient(application) as client:
        done = parse_sse(post(client, content="main khudkushi karna chahta hoon").text)[-1][1]
    assert done["helplines"] == ["Team-verified helpline text"]
    assert "Team-verified helpline text" in done["content"]
    assert fake.calls == []


def test_medical_decision_request_is_refused_without_llm(
    chat: TestClient, fake: FakeLlmAdapter
) -> None:
    done = parse_sse(post(chat, content="Do I have cancer?").text)[-1][1]
    assert done["route"] == "refusal"
    assert done["intent"] == "medical_decision"
    assert fake.calls == []


@pytest.mark.parametrize(
    "body",
    [
        {"content": "look", "image": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB"},
        {"content": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB"},
        {"content": "hi", "history": [{"role": "user", "content": "/9j/4AAQSkZJRgABAQ"}]},
        {"content": "hi", "screening_context": {**CONTEXT, "image_base64": "AAAA"}},
    ],
)
def test_image_payloads_are_rejected(
    chat: TestClient, fake: FakeLlmAdapter, body: dict[str, Any]
) -> None:
    response = chat.post(URL, json=body)
    assert response.status_code == 422
    payload = response.json()
    assert payload["error_code"] in {"VALIDATION_ERROR", "IMAGE_NOT_ALLOWED"}
    assert set(payload) == {"error_code", "message", "details", "request_id"}
    assert fake.calls == []


def test_multipart_upload_is_rejected(chat: TestClient, fake: FakeLlmAdapter) -> None:
    response = chat.post(URL, files={"file": ("x.png", b"\x89PNG\r\n", "image/png")})
    assert response.status_code == 422
    assert fake.calls == []


def test_inconsistent_screening_context_is_rejected(chat: TestClient) -> None:
    body = {"content": "hi", "screening_context": {**CONTEXT, "outcome": "non_oscc"}}
    response = chat.post(URL, json=body)
    assert response.status_code == 422
    assert response.json()["error_code"] == "VALIDATION_ERROR"


def test_rate_limit_returns_429_envelope(chat: TestClient) -> None:
    for _ in range(10):
        assert post(chat, content="hello").status_code == 200
    response = post(chat, content="hello")
    assert response.status_code == 429
    payload = response.json()
    assert payload["error_code"] == "RATE_LIMITED"
    assert set(payload) == {"error_code", "message", "details", "request_id"}
    assert int(response.headers["retry-after"]) >= 1


def _groq_app(monkeypatch: pytest.MonkeyPatch, handler: Any) -> FastAPI:
    application = create_app(Settings())
    settings = application.state.settings
    application.state.assistant.llm = GroqLlmAdapter(
        settings, transport=httpx.MockTransport(handler)
    )
    return application


def test_timeout_gives_fallback_with_site_links(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_only")
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ReadTimeout("slow", request=request)

    with TestClient(_groq_app(monkeypatch, handler)) as client:
        done = parse_sse(post(client, content="What is this project?").text)[-1][1]
    assert len(calls) == 2  # one retry
    assert done["route"] == "fallback"
    assert done["content"].startswith(FALLBACK_TEXT)
    assert {link["path"] for link in done["links"]} >= {"/", "/screening", "/hospitals"}


def test_missing_key_gives_fallback_without_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("no network without a key")

    with TestClient(_groq_app(monkeypatch, handler)) as client:
        done = parse_sse(post(client, content="What is this project?").text)[-1][1]
    assert done["route"] == "fallback"
    assert done["links"]


def test_knowledge_respects_the_token_budget() -> None:
    small = build_knowledge(default_docs_root(), token_budget=300)
    large = build_knowledge(default_docs_root(), token_budget=2500)
    assert small.missing == []
    assert len(small.system_prompt) < len(large.system_prompt)
    assert large.included[0].startswith("docs/results/MODEL_SELECTION.md")


def test_aster_knowledge_covers_site_and_general_education() -> None:
    knowledge = build_knowledge(default_docs_root(), token_budget=4500)
    assert "You are Aster" in knowledge.system_prompt
    assert "National Cancer Institute" in knowledge.system_prompt
    assert "biopsy" in knowledge.system_prompt
    assert "no in-app ranking" in knowledge.system_prompt
    assert "/fyp2/prescriptions" in knowledge.system_prompt
    assert any(
        section.startswith("docs/results/MODEL_SELECTION.md") for section in knowledge.included
    )
    targeted = knowledge.prompt_for("What was the test AUC for EfficientNet-B0?")
    assert "[Source: docs/results/" in targeted
    assert len(targeted) < len(knowledge.system_prompt)


def test_knowledge_degrades_when_docs_are_missing(tmp_path: Path) -> None:
    knowledge = build_knowledge(tmp_path, token_budget=2500)
    assert "No project documents are available" in knowledge.system_prompt
    assert "README.md" in knowledge.missing
