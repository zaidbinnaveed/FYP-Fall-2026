"""Google sign-in: server-side verification of a Google Identity Services ID token.

The SPA obtains the ID token (a JWT) from Google Identity Services and posts it to the API; this
adapter checks its signature against Google's public keys, the issuer, the expiry and that the
audience is ``GOOGLE_CLIENT_ID`` (``google.oauth2.id_token.verify_oauth2_token``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token


@dataclass(frozen=True)
class GoogleIdentity:
    subject: str
    email: str
    email_verified: bool
    name: str | None


class GoogleTokenError(Exception):
    """The ID token is invalid, expired, for another audience or lacks a verified email."""


class GoogleVerifier(Protocol):
    def verify(self, token: str) -> GoogleIdentity: ...


class GoogleIdTokenVerifier:
    def __init__(self, client_id: str) -> None:
        self._client_id = client_id
        self._request = google_requests.Request()

    def verify(self, token: str) -> GoogleIdentity:
        try:
            claims: dict[str, Any] = google_id_token.verify_oauth2_token(  # type: ignore[no-untyped-call]
                token, self._request, self._client_id
            )
        except Exception as exc:  # google-auth raises ValueError and transport errors
            raise GoogleTokenError(str(exc)) from exc
        email = claims.get("email")
        if not isinstance(email, str) or not email:
            raise GoogleTokenError("ID token has no email claim")
        name = claims.get("name")
        return GoogleIdentity(
            subject=str(claims.get("sub", "")),
            email=email,
            email_verified=bool(claims.get("email_verified", False)),
            name=name if isinstance(name, str) else None,
        )
