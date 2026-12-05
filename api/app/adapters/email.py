"""Email adapters for private local verification and authenticated SMTP delivery."""

from __future__ import annotations

import json
import logging
import smtplib
import ssl
from collections import deque
from email.message import EmailMessage
from pathlib import Path
from typing import Protocol

from app.core.errors import AppError

logger = logging.getLogger("app.email")

DEMO_EMAIL_NOTICE = "LOCAL EMAIL (private verification outbox)"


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


class SmtpEmailAdapter:
    def __init__(self, host: str, port: int, username: str, password: str, sender: str) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.sender = sender

    def send(self, to: str, subject: str, body: str, reply_to: str | None = None) -> None:
        message = EmailMessage()
        message["From"] = self.sender
        message["To"] = to
        message["Subject"] = subject
        if reply_to:
            message["Reply-To"] = reply_to
        message.set_content(body)
        with smtplib.SMTP(self.host, self.port, timeout=10) as connection:
            connection.starttls(context=ssl.create_default_context())
            connection.login(self.username, self.password)
            connection.send_message(message)

    def send_verification_email(self, to: str, link: str) -> None:
        self._send_account_link(to, "Verify your OSCC Health Intelligence account", link)

    def send_reset_email(self, to: str, link: str) -> None:
        self._send_account_link(to, "Reset your OSCC Health Intelligence password", link)

    def _send_account_link(self, to: str, subject: str, link: str) -> None:
        try:
            self.send(to, subject, link)
        except (OSError, ValueError):
            raise AppError(
                503, "EMAIL_UNAVAILABLE", "Email delivery is temporarily unavailable."
            ) from None
