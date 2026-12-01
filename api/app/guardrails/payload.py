"""Reject images or other binary payloads in assistant text (the assistant never sees images)."""

from __future__ import annotations

import re

_DATA_URI = re.compile(r"data:\s*[\w.+-]+/[\w.+-]+\s*;\s*base64", re.IGNORECASE)
# A long unbroken base64-looking run (images, files). Real prose never has 200 such characters.
_BASE64_RUN = re.compile(r"[A-Za-z0-9+/=_-]{200,}")
# Magic numbers of common image formats once base64-encoded: PNG, JPEG, GIF, WebP, TIFF.
_IMAGE_BASE64_PREFIX = re.compile(r"(?<![A-Za-z0-9+/])(iVBORw0KGgo|/9j/|R0lGOD|UklGR|SUkqA|TU0AK)")


def looks_like_binary_payload(text: str) -> bool:
    return bool(
        _DATA_URI.search(text) or _BASE64_RUN.search(text) or _IMAGE_BASE64_PREFIX.search(text)
    )
