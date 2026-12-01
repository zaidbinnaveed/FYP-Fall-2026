"""Request-scoped dependencies: unit of work, auth service and the current user."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request

from app.core.config import Settings
from app.db.models import User
from app.repositories.unit_of_work import UnitOfWork, unit_of_work
from app.services.auth import AuthService

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"


async def get_uow(request: Request) -> AsyncIterator[UnitOfWork]:
    async with unit_of_work(request.app.state.session_factory) as uow:
        yield uow


def get_auth_service(request: Request, uow: Annotated[UnitOfWork, Depends(get_uow)]) -> AuthService:
    settings: Settings = request.app.state.settings
    return AuthService(
        uow=uow,
        settings=settings,
        email=request.app.state.email,
        google=request.app.state.google_verifier,
        clock=request.app.state.clock,
        ip_address=request.client.host if request.client else None,
    )


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


async def current_user(request: Request, service: AuthServiceDep) -> User:
    return await service.authenticate_access(request.cookies.get(ACCESS_COOKIE))


CurrentUser = Annotated[User, Depends(current_user)]
