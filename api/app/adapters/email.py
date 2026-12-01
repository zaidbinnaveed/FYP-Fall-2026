"""Email provider adapter (SDS: Email (SMTP) Service).

FYP-I demo: :class:`ConsoleEmailAdapter` writes the message, including the link, to the server
log instead of sending it. The SMTP adapter (with retry and back-off) is FYP-II work.
"""

from __future__ import annotations

import json
import logging
from collections import deque
from pathlib import Path
from typing import Protocol

logger = logging.getLogger("app.email")

DEMO_EMAIL_NOTICE = "DEMO EMAIL (not sent; SMTP delivery is FYP-II)"


class EmailAdapter(Protocol):
    def send_verification_email(self, to: str, link: str) -> None: ...

    def send_reset_email(self, to: str, link: str) -> None: ...


class ConsoleEmailAdapter:
    """Logs each email at WARNING so it is visible in the console at every log level."""

    def __init__(self, outbox_file: Path | None = None) -> None:
        self.sent: deque[tuple[str, str, str]] = deque(maxlen=100)
        self._outbox = outbox_file

    def _emit(self, kind: str, to: str, link: str) -> None:
        self.sent.append((kind, to, link))
        logger.warning("%s | %s for %s | open: %s", DEMO_EMAIL_NOTICE, kind, to, link)
        if self._outbox is not None:
            self._outbox.parent.mkdir(parents=True, exist_ok=True)
            with self._outbox.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps({"kind": kind, "to": to, "link": link}) + "\n")

    def send_verification_email(self, to: str, link: str) -> None:
        self._emit("email verification", to, link)

    def send_reset_email(self, to: str, link: str) -> None:
        self._emit("password reset", to, link)
