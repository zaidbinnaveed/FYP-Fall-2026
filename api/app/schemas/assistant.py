"""Request schema of ``POST /api/v1/assistant/messages`` (stateless demo of SD6 msg 8).

Unknown fields are rejected (``extra="forbid"``), so an ``image`` or ``file`` field fails
validation; text that looks like base64 or a data URI is rejected by the router.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

MAX_CONTENT_CHARS = 2000
MAX_HISTORY = 10


class HistoryTurnIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=MAX_CONTENT_CHARS)


class ScreeningContextIn(BaseModel):
    """The user's demo result. Never an image: only the numbers and labels."""

    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    model: str = Field(min_length=1, max_length=80)
    outcome: Literal["oscc_suspected", "inconclusive", "non_oscc"]
    oscc_probability: float = Field(ge=0.0, le=1.0)
    tau: float = Field(gt=0.0, lt=1.0)
    margin: float = Field(ge=0.0, le=0.5)

    @model_validator(mode="after")
    def _outcome_matches_rule(self) -> ScreeningContextIn:
        """SRS Appendix B: the outcome must follow from p, tau and m."""
        p, tau, m = self.oscc_probability, self.tau, self.margin
        expected = (
            "oscc_suspected" if p >= tau + m else "non_oscc" if p < tau - m else "inconclusive"
        )
        if self.outcome != expected:
            raise ValueError(
                f"outcome '{self.outcome}' does not match p, tau and margin (expected '{expected}')"
            )
        return self


class AssistantMessageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: str | None = Field(default=None, max_length=64)
    content: str = Field(min_length=1, max_length=MAX_CONTENT_CHARS)
    history: list[HistoryTurnIn] = Field(default_factory=list, max_length=MAX_HISTORY)
    screening_context: ScreeningContextIn | None = None
