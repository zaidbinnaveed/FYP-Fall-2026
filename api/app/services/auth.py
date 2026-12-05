"""Accounts: registration, verification, login with lockout, refresh rotation, logout,
password reset and Google sign-in (SDS SD1, SD2, ST1; SRS UC-USR-01..03, FR-1.x).

Every method commits its own writes before raising, so a failed login still records the failure.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from app.adapters.email import EmailAdapter
from app.adapters.google_identity import GoogleTokenError, GoogleVerifier
from app.core.config import Settings
from app.core.errors import AppError, GenericErrorCode
from app.core.security import (
    EMAIL_VERIFICATION_TTL,
    PASSWORD_RESET_TTL,
    REFRESH_TOKEN_TTL,
    InvalidAccessToken,
    burn_password_check,
    create_access_token,
    decode_access_token,
    hash_password,
    new_opaque_token,
    token_digest,
    verify_password,
)
from app.core.time import to_iso_utc
from app.db.models import PatientProfile, ProfessionalProfile, User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas.auth import PatientProfileIn, ProfessionalProfileIn, RegisterIn

MAX_FAILED_LOGINS = 5  # SRS UC-USR-02 2b
LOCKOUT_DURATION = timedelta(minutes=15)

Clock = Callable[[], datetime]


class AuthErrorCode:
    """SDS codes (SD1, SD2) and the gap codes listed in docs/traceability.md."""

    EMAIL_EXISTS = "EMAIL_EXISTS"
    TOKEN_INVALID = "TOKEN_INVALID"  # noqa: S105 - error code, not a secret
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    ACCOUNT_LOCKED = "ACCOUNT_LOCKED"
    ACCOUNT_PENDING_APPROVAL = "ACCOUNT_PENDING_APPROVAL"
    SESSION_EXPIRED = "SESSION_EXPIRED"
    # Not in the SDS (gaps): login before verification, deactivated account, Google sign-in.
    ACCOUNT_PENDING_VERIFICATION = "ACCOUNT_PENDING_VERIFICATION"
    ACCOUNT_DEACTIVATED = "ACCOUNT_DEACTIVATED"
    GOOGLE_NOT_CONFIGURED = "GOOGLE_NOT_CONFIGURED"
    GOOGLE_TOKEN_INVALID = "GOOGLE_TOKEN_INVALID"  # noqa: S105 - error code, not a secret


@dataclass(frozen=True)
class Tokens:
    access_token: str
    refresh_token: str


@dataclass(frozen=True)
class Session:
    user: User
    tokens: Tokens


def _session_expired() -> AppError:
    return AppError(401, AuthErrorCode.SESSION_EXPIRED, "Your session has ended; please log in")


def _invalid_credentials() -> AppError:
    return AppError(401, AuthErrorCode.INVALID_CREDENTIALS, "Invalid email or password")


def _locked(locked_until: datetime) -> AppError:
    return AppError(
        423,
        AuthErrorCode.ACCOUNT_LOCKED,
        "Account locked, try again in 15 minutes",
        details={"locked_until": to_iso_utc(locked_until)},
    )


def profile_to_dict(profile: PatientProfile | ProfessionalProfile | None) -> dict[str, Any] | None:
    if profile is None:
        return None
    if isinstance(profile, PatientProfile):
        return {
            "patient_id": str(profile.patient_id),
            "date_of_birth": profile.date_of_birth.isoformat() if profile.date_of_birth else None,
            "sex": profile.sex,
            "city": profile.city,
            "emergency_contact_name": profile.emergency_contact_name,
            "emergency_contact_phone": profile.emergency_contact_phone,
        }
    return {
        "professional_id": str(profile.professional_id),
        "designation": profile.designation,
        "specialty": profile.specialty,
        "institution": profile.institution,
        "registration_number": profile.registration_number,
        "approved_at": to_iso_utc(profile.approved_at) if profile.approved_at else None,
    }


class AuthService:
    def __init__(
        self,
        uow: UnitOfWork,
        settings: Settings,
        email: EmailAdapter,
        google: GoogleVerifier | None,
        clock: Clock,
        ip_address: str | None = None,
    ) -> None:
        self._uow = uow
        self._settings = settings
        self._email = email
        self._google = google
        self._clock = clock
        self._ip = ip_address

    # ----- helpers -------------------------------------------------------------------------

    def _link(self, path: str, token: str) -> str:
        return f"{self._settings.public_app_url.rstrip('/')}{path}?token={token}"

    async def _audit(
        self,
        action: str,
        now: datetime,
        user: User | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        await self._uow.audit.append(
            action=action,
            entity_type="users",
            entity_id=user.user_id if user else None,
            actor_user_id=user.user_id if user else None,
            details=details,
            ip_address=self._ip,
            now=now,
        )

    async def _issue_verification(self, user: User, now: datetime) -> None:
        raw = new_opaque_token()
        await self._uow.tokens.insert_token(
            user_id=user.user_id,
            purpose="email_verification",
            token_hash=token_digest(raw),
            expires_at=now + EMAIL_VERIFICATION_TTL,
            now=now,
        )
        await self._uow.commit()
        await run_in_threadpool(
            self._email.send_verification_email, user.email, self._link("/verify-email", raw)
        )

    async def _issue_tokens(self, user: User, now: datetime) -> Tokens:
        raw = new_opaque_token()
        await self._uow.tokens.insert_token(
            user_id=user.user_id,
            purpose="refresh",
            token_hash=token_digest(raw),
            expires_at=now + REFRESH_TOKEN_TTL,
            now=now,
        )
        access = create_access_token(
            str(user.user_id), user.role, self._settings.jwt_secret.get_secret_value(), now
        )
        return Tokens(access_token=access, refresh_token=raw)

    async def _apply_verification(self, user: User, now: datetime) -> None:
        # ST1 role_check: patient -> active; professional -> pending_approval.
        status = "active" if user.role == "patient" else "pending_approval"
        await self._uow.users.set_status(user, status, now)

    async def _expire_lockout_if_over(self, user: User, now: datetime) -> None:
        if user.locked_until is not None and user.locked_until <= now:
            await self._uow.users.clear_lockout(user, now)

    def _refuse_if_not_allowed(self, user: User, now: datetime) -> None:
        if user.locked_until is not None and user.locked_until > now:
            raise _locked(user.locked_until)
        if user.account_status == "pending_verification":
            raise AppError(
                403,
                AuthErrorCode.ACCOUNT_PENDING_VERIFICATION,
                "Please verify your email address first; check your inbox for the link",
            )
        if user.account_status == "pending_approval":
            raise AppError(
                403, AuthErrorCode.ACCOUNT_PENDING_APPROVAL, "Awaiting administrator approval"
            )
        if user.account_status == "deactivated":
            raise AppError(403, AuthErrorCode.ACCOUNT_DEACTIVATED, "This account is deactivated")

    async def _record_login(self, user: User, now: datetime, method: str) -> Session:
        if user.failed_login_count or user.locked_until is not None:
            await self._uow.users.clear_lockout(user, now)
        tokens = await self._issue_tokens(user, now)
        await self._audit("auth.login", now, user, {"method": method})
        await self._uow.commit()
        return Session(user=user, tokens=tokens)

    # ----- UC-USR-01 -----------------------------------------------------------------------

    async def register(self, dto: RegisterIn) -> User:
        now = self._clock()
        profile_model = PatientProfileIn if dto.role == "patient" else ProfessionalProfileIn
        try:
            profile = profile_model.model_validate(dto.profile).model_dump()
        except ValidationError as exc:
            raise AppError(
                422,
                GenericErrorCode.VALIDATION_ERROR.value,
                "Request validation failed",
                details=[
                    {
                        "loc": ["body", "profile", *err["loc"]],
                        "msg": err["msg"],
                        "type": err["type"],
                    }
                    for err in exc.errors()
                ],
            ) from exc
        if await self._uow.users.find_user_by_email(dto.email) is not None:
            raise AppError(
                409, AuthErrorCode.EMAIL_EXISTS, "An account with this email already exists"
            )
        user = await self._uow.users.create_user_with_profile(
            full_name=dto.full_name,
            email=dto.email,
            password_hash=hash_password(dto.password),
            role=dto.role,
            phone=dto.phone,
            profile=profile,
            status="pending_verification",
            now=now,
        )
        await self._audit("auth.register", now, user, {"role": dto.role})
        await self._issue_verification(user, now)
        return user

    async def verify_email(self, token: str) -> str:
        now = self._clock()
        record = await self._uow.tokens.find_valid_token(
            token_digest(token), "email_verification", now
        )
        user = await self._uow.users.get(record.user_id) if record else None
        if record is None or user is None or user.account_status != "pending_verification":
            raise AppError(
                400,
                AuthErrorCode.TOKEN_INVALID,
                "This verification link is invalid, expired or already used",
            )
        await self._uow.tokens.mark_used(record, now)
        await self._apply_verification(user, now)
        await self._audit("auth.verify_email", now, user, {"account_status": user.account_status})
        await self._uow.commit()
        return user.account_status

    async def resend_verification(self, email: str) -> None:
        """Generic reply whatever the outcome; a new link only for an unverified account."""
        now = self._clock()
        user = await self._uow.users.find_user_by_email(email)
        if user is None or user.account_status != "pending_verification":
            return
        await self._issue_verification(user, now)

    # ----- UC-USR-02 -----------------------------------------------------------------------

    async def login(self, email: str, password: str) -> Session:
        now = self._clock()
        user = await self._uow.users.find_user_by_email(email)
        if user is None:
            burn_password_check(password)
            await self._audit("auth.login_failed", now, None, {"reason": "unknown_email"})
            await self._uow.commit()
            raise _invalid_credentials()

        if user.locked_until is not None and user.locked_until > now:
            await self._audit("auth.login_failed", now, user, {"reason": "locked"})
            await self._uow.commit()
            raise _locked(user.locked_until)
        await self._expire_lockout_if_over(user, now)

        if not verify_password(user.password_hash, password):
            count = await self._uow.users.increment_failed_login(user, now)
            await self._audit("auth.login_failed", now, user, {"reason": "wrong_password"})
            if count >= MAX_FAILED_LOGINS:
                locked_until = now + LOCKOUT_DURATION
                await self._uow.users.lock_account(user, locked_until, now)
                await self._audit("auth.account_locked", now, user, {"failed_login_count": count})
                await self._uow.commit()
                raise _locked(locked_until)
            await self._uow.commit()
            raise _invalid_credentials()

        try:
            self._refuse_if_not_allowed(user, now)
        except AppError as exc:
            await self._audit("auth.login_failed", now, user, {"reason": exc.error_code})
            await self._uow.commit()
            raise
        return await self._record_login(user, now, "password")

    async def rotate_refresh_token(self, refresh_token: str | None) -> Session:
        now = self._clock()
        if not refresh_token:
            raise _session_expired()
        digest = token_digest(refresh_token)
        record = await self._uow.tokens.find_valid_token(digest, "refresh", now)
        if record is None:
            raise _session_expired()
        user = await self._uow.users.get(record.user_id)
        await self._uow.tokens.mark_used(record, now)
        if user is None or user.account_status not in ("active", "locked"):
            await self._uow.commit()
            raise _session_expired()
        tokens = await self._issue_tokens(user, now)
        await self._uow.commit()
        return Session(user=user, tokens=tokens)

    async def logout(self, refresh_token: str | None) -> None:
        if not refresh_token:
            return
        now = self._clock()
        digest = token_digest(refresh_token)
        record = await self._uow.tokens.find_valid_token(digest, "refresh", now)
        if record is None:
            return
        await self._uow.tokens.mark_used(record, now)
        user = await self._uow.users.get(record.user_id)
        await self._audit("auth.logout", now, user)
        await self._uow.commit()

    async def authenticate_access(self, access_token: str | None) -> User:
        if not access_token:
            raise AppError(401, GenericErrorCode.UNAUTHENTICATED.value, "Please log in")
        try:
            claims = decode_access_token(
                access_token, self._settings.jwt_secret.get_secret_value(), self._clock()
            )
            user_id = uuid.UUID(claims.user_id)
        except (InvalidAccessToken, ValueError) as exc:
            raise AppError(
                401, GenericErrorCode.UNAUTHENTICATED.value, "Your session has expired"
            ) from exc
        user = await self._uow.users.get(user_id)
        if user is None or user.account_status == "deactivated":
            raise AppError(401, GenericErrorCode.UNAUTHENTICATED.value, "Please log in")
        return user

    async def get_profile(self, user: User) -> dict[str, Any] | None:
        return profile_to_dict(await self._uow.users.find_profile(user))

    # ----- UC-USR-03 -----------------------------------------------------------------------

    async def request_password_reset(self, email: str) -> None:
        now = self._clock()
        user = await self._uow.users.find_user_by_email(email)
        if user is None or user.account_status == "deactivated":
            return  # 2a: same generic reply, no email sent
        raw = new_opaque_token()
        await self._uow.tokens.insert_token(
            user_id=user.user_id,
            purpose="password_reset",
            token_hash=token_digest(raw),
            expires_at=now + PASSWORD_RESET_TTL,
            now=now,
        )
        await self._audit("auth.password_reset_requested", now, user)
        await self._uow.commit()
        await run_in_threadpool(
            self._email.send_reset_email, user.email, self._link("/reset-password", raw)
        )

    async def confirm_password_reset(self, token: str, new_password: str) -> None:
        now = self._clock()
        digest = token_digest(token)
        record = await self._uow.tokens.find_valid_token(digest, "password_reset", now)
        user = await self._uow.users.get(record.user_id) if record else None
        if record is None or user is None:
            raise AppError(
                400,
                AuthErrorCode.TOKEN_INVALID,
                "This reset link is invalid, expired or already used; request a new one",
            )
        await self._uow.users.update_password_hash(user, hash_password(new_password), now)
        await self._uow.tokens.mark_used(record, now)
        await self._uow.tokens.revoke_user_tokens(user.user_id, "refresh", now)
        await self._uow.users.clear_lockout(user, now)
        await self._audit("auth.password_reset", now, user)
        await self._uow.commit()

    # ----- Google sign-in (gap: not in the SDS) ---------------------------------------------

    async def google_sign_in(self, id_token: str) -> Session:
        if self._google is None:
            raise AppError(
                503, AuthErrorCode.GOOGLE_NOT_CONFIGURED, "Google sign-in is not configured"
            )
        verifier = self._google
        try:
            identity = await run_in_threadpool(verifier.verify, id_token)
        except GoogleTokenError as exc:
            raise AppError(
                401, AuthErrorCode.GOOGLE_TOKEN_INVALID, "Google sign-in failed; please try again"
            ) from exc
        if not identity.email_verified:
            raise AppError(
                401,
                AuthErrorCode.GOOGLE_TOKEN_INVALID,
                "Your Google account email is not verified",
            )
        now = self._clock()
        user = await self._uow.users.find_user_by_email(identity.email)
        if user is None:
            full_name = (identity.name or identity.email.split("@", 1)[0]).strip()[:120]
            user = await self._uow.users.create_user_with_profile(
                full_name=full_name or "Google user",
                email=identity.email,
                # No password is known; a random one is hashed so the column stays NOT NULL.
                # The user can set a password later with "Forgot password".
                password_hash=hash_password(new_opaque_token()),
                role="patient",
                phone=None,
                profile={},
                status="active",
                now=now,
            )
            await self._audit("auth.register", now, user, {"role": "patient", "method": "google"})
        elif user.account_status == "pending_verification":
            # Google has proven ownership of the email address.
            await self._apply_verification(user, now)
            await self._audit("auth.verify_email", now, user, {"method": "google"})
        await self._expire_lockout_if_over(user, now)
        try:
            self._refuse_if_not_allowed(user, now)
        except AppError as exc:
            await self._audit("auth.login_failed", now, user, {"reason": exc.error_code})
            await self._uow.commit()
            raise
        return await self._record_login(user, now, "google")
