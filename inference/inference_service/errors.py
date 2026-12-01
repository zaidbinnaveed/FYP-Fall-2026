"""Use-case errors raised by the inference service, rendered in the standard error envelope."""

from __future__ import annotations

from typing import Any

# FR-2.2 / UC-SCR-01 alternate 3b. The SDS error catalogue names no code for this case; the
# name is ours and the message is the SRS wording.
NOT_HE_IMAGE = "NOT_HE_IMAGE"
NOT_HE_IMAGE_MESSAGE = "This does not appear to be an H&E-stained histopathology image"


class InferenceError(Exception):
    def __init__(
        self, status_code: int, error_code: str, message: str, details: Any = None
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        self.details = details
