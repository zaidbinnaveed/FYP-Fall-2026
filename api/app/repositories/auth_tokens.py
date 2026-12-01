"""SQL for ``auth_tokens``: hashed refresh, password-reset and verification tokens."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AuthToken


class AuthTokenRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def insert_token(
        self,
        *,
        user_id: uuid.UUID,
        purpose: str,
        token_hash: str,
        expires_at: datetime,
        now: datetime,
    ) -> AuthToken:
        token = AuthToken(
            user_id=user_id,
            purpose=purpose,
            token_hash=token_hash,
            expires_at=expires_at,
            created_at=now,
        )
        self._session.add(token)
        await self._session.flush()
        return token

    async def find_by_hash(self, token_hash: str, purpose: str) -> AuthToken | None:
        result = await self._session.execute(
            select(AuthToken).where(
                AuthToken.token_hash == token_hash, AuthToken.purpose == purpose
            )
        )
        return result.scalar_one_or_none()

    async def find_valid_token(
        self, token_hash: str, purpose: str, now: datetime
    ) -> AuthToken | None:
        """An unused, unexpired token with this hash and purpose."""
        result = await self._session.execute(
            select(AuthToken).where(
                AuthToken.token_hash == token_hash,
                AuthToken.purpose == purpose,
                AuthToken.used_at.is_(None),
                AuthToken.expires_at > now,
            )
        )
        return result.scalar_one_or_none()

    async def mark_used(self, token: AuthToken, now: datetime) -> None:
        token.used_at = now
        await self._session.flush()

    async def revoke_token(self, token_hash: str, purpose: str, now: datetime) -> None:
        await self._session.execute(
            update(AuthToken)
            .where(
                AuthToken.token_hash == token_hash,
                AuthToken.purpose == purpose,
                AuthToken.used_at.is_(None),
            )
            .values(used_at=now)
        )

    async def revoke_user_tokens(self, user_id: uuid.UUID, purpose: str, now: datetime) -> int:
        result = await self._session.execute(
            update(AuthToken)
            .where(
                AuthToken.user_id == user_id,
                AuthToken.purpose == purpose,
                AuthToken.used_at.is_(None),
            )
            .values(used_at=now)
        )
        return int(getattr(result, "rowcount", 0) or 0)
