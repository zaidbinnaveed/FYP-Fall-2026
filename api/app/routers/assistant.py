"""Guarded project assistant: ``POST /api/v1/assistant/messages`` (SSE).

Stateless demo of SDS SD6 ``POST /api/v1/chat/sessions/{id}/messages``: no account, session or
storage yet (those need Phase D1 auth and the chat tables). The complete reply is produced and
checked first; only then does the response start, streaming the already-checked text in chunks.

SSE events, in order:
- ``meta``  {message_id, route, intent, safety_flag}
- ``delta`` {text} (one or more; concatenated they equal ``done.content``)
- ``done``  {message_id, content, route, intent, safety_flag, helplines, links, proposed_action,
  disclaimer}
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Request
from sse_starlette import EventSourceResponse

from app.core.errors import AppError, GenericErrorCode
from app.guardrails.payload import looks_like_binary_payload
from app.guardrails.rate_limit import SlidingWindowRateLimiter
from app.schemas.assistant import AssistantMessageIn
from app.services.assistant import AssistantReply, AssistantService, HistoryTurn, ScreeningContext

router = APIRouter(prefix="/api/v1/assistant", tags=["assistant"])

IMAGE_NOT_ALLOWED = "IMAGE_NOT_ALLOWED"
CHUNK_CHARS = 48


def get_assistant(request: Request) -> AssistantService:
    service: AssistantService = request.app.state.assistant
    return service


def enforce_rate_limit(request: Request) -> None:
    limiter: SlidingWindowRateLimiter = request.app.state.assistant_rate_limiter
    client = request.client.host if request.client else "unknown"
    decision = limiter.hit(client)
    if not decision.allowed:
        raise AppError(
            429,
            GenericErrorCode.RATE_LIMITED.value,
            "Too many assistant messages. Please wait a moment and try again.",
            details={"retry_after_seconds": decision.retry_after_seconds},
            headers={"Retry-After": str(decision.retry_after_seconds)},
        )


def chunk_text(text: str, size: int = CHUNK_CHARS) -> list[str]:
    """Split at word boundaries into pieces of about ``size`` characters (lossless)."""
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            space = text.rfind(" ", start + 1, end)
            if space > start:
                end = space + 1
        chunks.append(text[start:end])
        start = end
    return chunks


def sse_events(reply: AssistantReply) -> list[dict[str, str]]:
    """The full event list for an already-checked reply."""

    def event(name: str, data: dict[str, Any]) -> dict[str, str]:
        return {"event": name, "data": json.dumps(data, ensure_ascii=False)}

    meta = {
        "message_id": reply.message_id,
        "route": reply.route,
        "intent": reply.intent,
        "safety_flag": reply.safety_flag,
    }
    done = {
        **meta,
        "content": reply.content,
        "helplines": reply.helplines,
        "links": [asdict(link) for link in reply.links],
        "proposed_action": asdict(reply.proposed_action) if reply.proposed_action else None,
        "disclaimer": reply.disclaimer,
    }
    return [
        event("meta", meta),
        *(event("delta", {"text": piece}) for piece in chunk_text(reply.content)),
        event("done", done),
    ]


@router.post(
    "/messages",
    summary="Send a message to the guarded project assistant (SSE reply)",
    response_class=EventSourceResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def post_message(
    body: AssistantMessageIn,
    service: AssistantService = Depends(get_assistant),  # noqa: B008 - FastAPI dependency
) -> EventSourceResponse:
    texts = [body.content, *(turn.content for turn in body.history)]
    if body.screening_context is not None:
        texts.append(body.screening_context.model)
    if any(looks_like_binary_payload(text) for text in texts):
        raise AppError(
            422,
            IMAGE_NOT_ALLOWED,
            "The assistant accepts text only; images and files are not allowed.",
        )

    context = (
        ScreeningContext(**body.screening_context.model_dump())
        if body.screening_context is not None
        else None
    )
    history = [HistoryTurn(role=t.role, content=t.content) for t in body.history]
    # The whole pipeline, including the output check on the FULL reply, finishes here, before
    # the response object exists. Nothing can reach the client earlier.
    reply = await service.handle_message(body.content, history, context, body.page)
    events = sse_events(reply)

    async def stream() -> AsyncIterator[dict[str, str]]:
        for item in events:
            yield item

    return EventSourceResponse(stream(), headers={"Cache-Control": "no-store"})
