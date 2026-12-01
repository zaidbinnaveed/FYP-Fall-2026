"""Password hashing (Argon2id), the access JWT and opaque single-use tokens.

* Passwords: Argon2id via ``argon2-cffi`` (NFR-SEC-01).
* Access token: HS256 JWT, 15 minutes, claims ``sub`` (user_id), ``role``, ``iat``, ``exp``.
  Expiry is checked against the injected clock so tests can freeze time.
* Refresh, password-reset and verification tokens are opaque random strings; only their SHA-256
  hex digest is stored (``auth_tokens.token_hash``, VARCHAR(64)).
"""

from __future__ import annotations

import hashlib
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from argon2.low_level import Type

ACCESS_TOKEN_TTL = timedelta(minutes=15)
REFRESH_TOKEN_TTL = timedelta(days=7)
EMAIL_VERIFICATION_TTL = timedelta(hours=24)
PASSWORD_RESET_TTL = timedelta(minutes=30)
JWT_ALGORITHM = "HS256"

# SRS UC-USR-01 step 2: at least 10 characters with letters and digits. The upper bound keeps
# Argon2 hashing cost bounded.
PASSWORD_MIN_LENGTH = 10
PASSWORD_MAX_LENGTH = 128
_LETTER = re.compile(r"[A-Za-z]")
_DIGIT = re.compile(r"\d")

_hasher = PasswordHasher(type=Type.ID)
# Verified against when the email is unknown, so both paths cost one Argon2 verification.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


def password_policy_error(password: str) -> str | None:
    """Human-readable reason the password fails the SRS policy, or ``None`` if it passes."""
    if len(password) < PASSWORD_MIN_LENGTH:
        return f"Password must be at least {PASSWORD_MIN_LENGTH} characters long"
    if len(password) > PASSWORD_MAX_LENGTH:
        return f"Password must be at most {PASSWORD_MAX_LENGTH} characters long"
    if not _LETTER.search(password) or not _DIGIT.search(password):
        return "Password must contain both letters and digits"
    return None


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def burn_password_check(password: str) -> None:
    """Spend the same time as a real verification (unknown email; no user enumeration)."""
    verify_password(_DUMMY_HASH, password)


def new_opaque_token() -> str:
    return secrets.token_urlsafe(32)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class AccessClaims:
    user_id: str
    role: str
    expires_at: datetime


class InvalidAccessToken(Exception):
    """The access token is missing, malformed, badly signed or expired."""


def create_access_token(user_id: str, role: str, secret: str, now: datetime) -> str:
    payload = {
        "sub": user_id,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + ACCESS_TOKEN_TTL).timestamp()),
        "typ": "access",
    }
    return jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str, secret: str, now: datetime) -> AccessClaims:
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[JWT_ALGORITHM],
            options={"verify_exp": False, "require": ["sub", "role", "exp", "typ"]},
        )
    except jwt.PyJWTError as exc:
        raise InvalidAccessToken(str(exc)) from exc
    if payload.get("typ") != "access":
        raise InvalidAccessToken("not an access token")
    exp = int(payload["exp"])
    if now.timestamp() >= exp:
        raise InvalidAccessToken("access token expired")
    return AccessClaims(
        user_id=str(payload["sub"]),
        role=str(payload["role"]),
        expires_at=datetime.fromtimestamp(exp, tz=now.tzinfo),
    )
