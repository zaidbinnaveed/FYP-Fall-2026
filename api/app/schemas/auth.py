"""Request and response bodies for /api/v1/auth/* and /api/v1/users/me (SDS Appendix B)."""

from __future__ import annotations

import re
import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.security import password_policy_error

# Pragmatic syntax check (one "@", a dot in the domain, no spaces); ownership is proven by the
# verification link.
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalise_email(value: str) -> str:
    value = value.strip().lower()
    if len(value) > 255 or not _EMAIL.match(value):
        raise ValueError("Enter a valid email address")
    return value


def _check_password(value: str) -> str:
    reason = password_policy_error(value)
    if reason:
        raise ValueError(reason)
    return value


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PatientProfileIn(_Strict):
    date_of_birth: date | None = None
    sex: Literal["female", "male", "other", "undisclosed"] | None = None
    city: str | None = Field(default=None, max_length=80)
    emergency_contact_name: str | None = Field(default=None, max_length=120)
    emergency_contact_phone: str | None = Field(default=None, max_length=20)


class ProfessionalProfileIn(_Strict):
    designation: str = Field(min_length=1, max_length=80)
    specialty: Literal["pathologist", "oncologist", "ent_specialist", "dentist", "lab_technician"]
    institution: str = Field(min_length=1, max_length=150)
    registration_number: str | None = Field(default=None, max_length=30)


class RegisterIn(_Strict):
    full_name: str = Field(min_length=1, max_length=120)
    email: str
    password: str
    role: Literal["patient", "professional"]
    phone: str | None = Field(default=None, max_length=20)
    profile: dict[str, Any] = Field(default_factory=dict)

    @field_validator("email")
    @classmethod
    def _valid_email(cls, value: str) -> str:
        return _normalise_email(value)

    @field_validator("password")
    @classmethod
    def _valid_password(cls, value: str) -> str:
        return _check_password(value)

    @field_validator("full_name")
    @classmethod
    def _name_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Full name is required")
        return value


class RegisterOut(BaseModel):
    user_id: uuid.UUID
    account_status: str


class TokenIn(_Strict):
    token: str = Field(min_length=1, max_length=512)


class AccountStatusOut(BaseModel):
    account_status: str


class EmailIn(_Strict):
    email: str

    @field_validator("email")
    @classmethod
    def _valid_email(cls, value: str) -> str:
        return _normalise_email(value)


class LoginIn(_Strict):
    email: str = Field(max_length=255)
    password: str = Field(min_length=1, max_length=1024)

    @field_validator("email")
    @classmethod
    def _lower(cls, value: str) -> str:
        return value.strip().lower()


class SessionOut(BaseModel):
    """Login, refresh and Google sign-in body; the tokens travel only in httpOnly cookies."""

    user_id: uuid.UUID
    role: str
    full_name: str


class PasswordResetConfirmIn(_Strict):
    token: str = Field(min_length=1, max_length=512)
    new_password: str

    @field_validator("new_password")
    @classmethod
    def _valid_password(cls, value: str) -> str:
        return _check_password(value)


class GoogleSignInIn(_Strict):
    id_token: str = Field(min_length=1, max_length=8192)


class AuthConfigOut(BaseModel):
    google_client_id: str | None
    demo_mode: bool
    email_delivery: bool = False


class UserOut(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    role: str
    phone: str | None
    account_status: str
    created_at: datetime


class MeOut(BaseModel):
    user: UserOut
    profile: dict[str, Any] | None


class EmptyOut(BaseModel):
    pass
