"""SQL for ``users``, ``patient_profiles`` and ``professional_profiles`` (SD1, SD2, SD12)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import PatientProfile, ProfessionalProfile, User

MAX_FAILED_LOGIN_COUNT = 32767  # SMALLINT upper bound


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_user_by_email(self, email: str) -> User | None:
        result = await self._session.execute(select(User).where(User.email == email.lower()))
        return result.scalar_one_or_none()

    async def get(self, user_id: uuid.UUID) -> User | None:
        return await self._session.get(User, user_id)

    async def create_user_with_profile(
        self,
        *,
        full_name: str,
        email: str,
        password_hash: str,
        role: str,
        phone: str | None,
        profile: dict[str, Any],
        status: str,
        now: datetime,
    ) -> User:
        user = User(
            full_name=full_name,
            email=email.lower(),
            password_hash=password_hash,
            role=role,
            phone=phone,
            account_status=status,
            failed_login_count=0,
            created_at=now,
            updated_at=now,
        )
        self._session.add(user)
        await self._session.flush()
        if role == "patient":
            self._session.add(PatientProfile(user_id=user.user_id, **profile))
        elif role == "professional":
            self._session.add(ProfessionalProfile(user_id=user.user_id, **profile))
        await self._session.flush()
        return user

    async def find_profile(self, user: User) -> PatientProfile | ProfessionalProfile | None:
        if user.role == "patient":
            patient = await self._session.execute(
                select(PatientProfile).where(PatientProfile.user_id == user.user_id)
            )
            return patient.scalar_one_or_none()
        if user.role == "professional":
            professional = await self._session.execute(
                select(ProfessionalProfile).where(ProfessionalProfile.user_id == user.user_id)
            )
            return professional.scalar_one_or_none()
        return None

    async def set_status(self, user: User, status: str, now: datetime) -> None:
        user.account_status = status
        user.updated_at = now
        await self._session.flush()

    async def increment_failed_login(self, user: User, now: datetime) -> int:
        user.failed_login_count = min(user.failed_login_count + 1, MAX_FAILED_LOGIN_COUNT)
        user.updated_at = now
        await self._session.flush()
        return user.failed_login_count

    async def lock_account(self, user: User, locked_until: datetime, now: datetime) -> None:
        # ST1: only an active account moves to "locked"; any account gets the lockout window.
        if user.account_status == "active":
            user.account_status = "locked"
        user.locked_until = locked_until
        user.updated_at = now
        await self._session.flush()

    async def clear_lockout(self, user: User, now: datetime) -> None:
        # ST1: locked -> active after 15 min or a password reset; failed_login_count = 0.
        if user.account_status == "locked":
            user.account_status = "active"
        user.failed_login_count = 0
        user.locked_until = None
        user.updated_at = now
        await self._session.flush()

    async def update_password_hash(self, user: User, password_hash: str, now: datetime) -> None:
        user.password_hash = password_hash
        user.updated_at = now
        await self._session.flush()
