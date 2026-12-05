"""Standalone Aster API for the public preview. It starts no account or inference service."""

from dataclasses import replace
from pathlib import Path

from fastapi import FastAPI

from app.adapters.llm import GroqLlmAdapter
from app.core.config import Settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.request_id import RequestIdMiddleware
from app.guardrails.rate_limit import SlidingWindowRateLimiter
from app.routers.assistant import router
from app.services.assistant import AssistantService
from app.services.assistant_knowledge import build_knowledge, default_docs_root


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        settings = Settings(app_profile="demo")
    configure_logging(settings.log_level, service="aster")
    docs = (
        Path(settings.assistant_docs_root) if settings.assistant_docs_root else default_docs_root()
    )
    knowledge = build_knowledge(docs, settings.assistant_prompt_token_budget)
    availability = (
        "Public release availability: Aster and research information are live. "
        "Image Screening (/screening) only displays sample results. Users cannot upload images "
        "or create accounts in this release. Google sign-in is deferred. Find Care opens Google "
        "Maps. Contact Us links to the support mailbox. Never offer an upload or live result."
    )
    knowledge = replace(knowledge, instructions=f"{knowledge.instructions}\n{availability}")
    app = FastAPI(title="Aster", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.assistant = AssistantService(
        llm=GroqLlmAdapter(settings),
        system_prompt=knowledge.system_prompt,
        helpline_text=settings.helpline_text,
        knowledge=knowledge,
    )
    app.state.assistant_rate_limiter = SlidingWindowRateLimiter(
        settings.assistant_rate_limit_per_minute,
        window_seconds=60.0,
    )
    register_error_handlers(app)
    app.add_middleware(RequestIdMiddleware)
    app.include_router(router)
    return app
