"""FastAPI application factory."""

from __future__ import annotations

import logging
import tempfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from app import __version__
from app.adapters.email import ConsoleEmailAdapter, SmtpEmailAdapter
from app.adapters.google_identity import GoogleIdTokenVerifier
from app.adapters.inference import HttpInferenceAdapter
from app.adapters.llm import GroqLlmAdapter
from app.adapters.storage import StorageAdapter
from app.core.config import Settings, get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.request_id import REQUEST_ID_HEADER, RequestIdMiddleware
from app.core.time import utc_now
from app.db.session import create_engine, create_schema, create_session_factory, ping
from app.guardrails.rate_limit import SlidingWindowRateLimiter
from app.routers import assistant, auth, contact, health, screenings, users
from app.services.assistant import AssistantService
from app.services.assistant_knowledge import build_knowledge, default_docs_root
from app.services.screening import ExplanationSigner, ScreeningService

logger = logging.getLogger("app.main")

API_PREFIX = "/api/v1"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, service="api")

    engine = create_engine(settings)
    storage = StorageAdapter(settings)

    docs_root = (
        Path(settings.assistant_docs_root) if settings.assistant_docs_root else default_docs_root()
    )
    knowledge = build_knowledge(docs_root, settings.assistant_prompt_token_budget)
    assistant_service = AssistantService(
        llm=GroqLlmAdapter(settings),
        system_prompt=knowledge.system_prompt,
        knowledge=knowledge,
        helpline_text=settings.helpline_text,
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if settings.uses_sqlite:
            # Demo profile: no Alembic for SQLite; the account tables are created here.
            await create_schema(engine)
            logger.warning("Local SQLite profile: database tables initialized.")
        yield
        await engine.dispose()

    app = FastAPI(
        title="OSCC Health Intelligence API",
        version=__version__,
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    app.state.storage = storage
    app.state.smtp = (
        SmtpEmailAdapter(
            settings.smtp_host,
            settings.smtp_port,
            settings.smtp_username,
            settings.smtp_password.get_secret_value(),
            settings.smtp_from,
        )
        if settings.email_configured
        else None
    )
    app.state.contact_rate_limiter = SlidingWindowRateLimiter(4, window_seconds=600.0)
    app.state.email = app.state.smtp or ConsoleEmailAdapter(
        Path(settings.demo_outbox_file) if settings.demo_outbox_file else None
    )
    upload_dir = (
        Path(settings.screening_upload_dir)
        if settings.screening_upload_dir
        else Path(tempfile.gettempdir()) / "oscc-screenings"
    )
    app.state.screening_service = ScreeningService(
        inference=HttpInferenceAdapter(settings.inference_url, settings.inference_timeout_seconds),
        upload_dir=upload_dir,
        explanation_dir=Path(settings.explanation_dir) if settings.explanation_dir else None,
        max_bytes=settings.screening_max_upload_bytes,
        signer=ExplanationSigner(
            settings.jwt_secret.get_secret_value().encode(), settings.explanation_url_ttl_seconds
        ),
    )
    app.state.google_verifier = (
        GoogleIdTokenVerifier(settings.google_client_id) if settings.google_client_id else None
    )
    app.state.clock = utc_now
    app.state.readiness_timeout_seconds = settings.readiness_timeout_seconds
    app.state.assistant = assistant_service
    app.state.assistant_knowledge = knowledge
    app.state.assistant_rate_limiter = SlidingWindowRateLimiter(
        settings.assistant_rate_limit_per_minute, window_seconds=60.0
    )

    async def db_probe() -> None:
        await ping(engine, settings.readiness_timeout_seconds)

    async def storage_probe() -> None:
        await run_in_threadpool(storage.ping)

    # The demo profile has no object storage, so readiness checks only the database.
    app.state.probes = (
        {"db": db_probe} if settings.is_demo else {"db": db_probe, "storage": storage_probe}
    )

    register_error_handlers(app)
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", REQUEST_ID_HEADER],
        expose_headers=[REQUEST_ID_HEADER],
    )
    app.include_router(health.router)
    app.include_router(assistant.router)
    app.include_router(screenings.router)
    app.include_router(auth.router)
    app.include_router(contact.router)
    app.include_router(users.router)
    return app
