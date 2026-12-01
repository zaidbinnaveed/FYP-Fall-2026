"""One database transaction with the repositories bound to it.

Services receive a :class:`UnitOfWork` so they never import SQLAlchemy themselves.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.repositories.audit_logs import AuditLogRepository
from app.repositories.auth_tokens import AuthTokenRepository
from app.repositories.users import UserRepository


class UnitOfWork:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self.users = UserRepository(session)
        self.tokens = AuthTokenRepository(session)
        self.audit = AuditLogRepository(session)

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()


@asynccontextmanager
async def unit_of_work(factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[UnitOfWork]:
    """Yields a unit of work; anything not committed is rolled back on exit."""
    async with factory() as session:
        yield UnitOfWork(session)
