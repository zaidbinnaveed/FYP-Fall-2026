"""FastAPI application factory."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from app import __version__
from app.adapters.email import ConsoleEmailAdapter
from app.adapters.google_identity import GoogleIdTokenVerifier
from app.adapters.storage import StorageAdapter
from app.core.config import Settings, get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.request_id import REQUEST_ID_HEADER, RequestIdMiddleware
from app.core.time import utc_now
from app.db.session import create_engine, create_schema, create_session_factory, ping
from app.routers import auth, health, users

logger = logging.getLogger("app.main")

API_PREFIX = "/api/v1"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, service="api")

    engine = create_engine(settings)
    storage = StorageAdapter(settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if settings.uses_sqlite:
            # Demo profile: no Alembic for SQLite; the account tables are created here.
            await create_schema(engine)
            logger.warning(
                "demo profile: SQLite database, tables created at startup; "
                "emails are written to this log (SMTP is FYP-II)"
            )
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
    app.state.email = ConsoleEmailAdapter()
    app.state.google_verifier = (
        GoogleIdTokenVerifier(settings.google_client_id) if settings.google_client_id else None
    )
    app.state.clock = utc_now
    app.state.readiness_timeout_seconds = settings.readiness_timeout_seconds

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
    app.include_router(auth.router)
    app.include_router(users.router)
    return app
