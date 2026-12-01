"""Local URIs (a path or ``file://``) confined to a configured folder."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname

from inference_service.errors import InferenceError


def resolve_local_uri(uri: str, root: Path | None, field: str) -> Path:
    """The file ``uri`` names, which must resolve (symlinks included) inside ``root``.

    Relative paths are taken relative to ``root``. Any other scheme is rejected: object-storage
    URIs are fetched by the API's storage adapter, not by this service."""
    if root is None:
        raise InferenceError(
            503, "SERVICE_UNAVAILABLE", f"no folder is configured for {field}", {"field": field}
        )
    if not uri or "\x00" in uri:
        raise InferenceError(
            422, "VALIDATION_ERROR", f"{field} is empty or invalid", {"field": field}
        )
    parsed = urlparse(uri)
    if parsed.scheme == "file":
        if parsed.netloc not in ("", "localhost"):
            raise InferenceError(
                422, "VALIDATION_ERROR", f"{field} must be a local file", {"field": field}
            )
        path = Path(url2pathname(unquote(parsed.path)))
    elif "://" in uri:
        raise InferenceError(
            422,
            "VALIDATION_ERROR",
            f"{field} must be a local path or file:// URI",
            {"field": field, "scheme": parsed.scheme},
        )
    else:
        path = Path(uri)
    base = root.resolve()
    target = (path if path.is_absolute() else base / path).resolve()
    if not target.is_relative_to(base):
        raise InferenceError(
            422,
            "VALIDATION_ERROR",
            f"{field} is outside the allowed folder",
            {"field": field},
        )
    if not target.is_file():
        raise InferenceError(404, "NOT_FOUND", f"{field} does not exist", {"field": field})
    return target
