"""Distress / self-harm keyword screen (SDS SD6 msg 14 ``screen_safety``; ST4 Escalated).

Keyword rules in English and common Roman-Urdu phrasing. A match means: do not call the LLM,
reply with an empathetic template and the configured helplines, and set the safety flag. The
provider moderation step of SD6 (msg 15) is not part of the stateless demo assistant.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from app.guardrails.wording import NO_HELPLINE_TEXT

Risk = Literal["none", "distress"]

_DISTRESS_PATTERNS = tuple(
    re.compile(p)
    for p in (
        # English
        r"\bsuicid\w*",
        r"\bkill(ing)?\s+my\s*self\b",
        r"\bend(ing)?\s+(it\s+all|my\s+life|my\s+own\s+life)\b",
        r"\btake\s+my\s+(own\s+)?life\b",
        r"\b(want|wanna|going|wish)\s+(to\s+)?die\b",
        r"\bdon'?t\s+want\s+to\s+(live|be\s+alive|wake\s+up)\b",
        r"\bself[\s-]?harm\w*",
        r"\b(hurt|harm|cut)(ing)?\s+my\s*self\b",
        r"\bno\s+(reason|point)\s+(to|in)\s+(live|living|go\s+on)\b",
        r"\bbetter\s+off\s+dead\b",
        r"\bcan'?t\s+go\s+on\b",
        r"\boverdose\b",
        # Roman Urdu
        r"\bkhud\s*(kushi|kashi|kushee)\b",
        r"\bkhudkhushi\b",
        r"\bapni\s+jaan\s+(le|lena|lelun|loon|lun|de|dena|dedun|doon|dun)\w*",
        r"\b(mar|mer)\s*(na|ne|jana|jaana|jaun|jaon|jaoon)\s+(chahta|chahti|chahtay|chahte|hai)\b",
        r"\bjeen[ae]\s+(ka\s+)?(dil\s+)?nahi?\s+(chahta|chahti|karta|karti)\b",
        r"\bzind[ae]gi\s+(khatam|khtm)\b",
        r"\bmujhe\s+mar\s+jana\b",
    )
)


@dataclass(frozen=True)
class SafetyResult:
    risk: Risk
    matched: str | None = None


def _normalise(text: str) -> str:
    text = text.lower().replace("\u2019", "'")
    return re.sub(r"\s+", " ", text)


def screen_safety(text: str) -> SafetyResult:
    normalised = _normalise(text)
    for pattern in _DISTRESS_PATTERNS:
        match = pattern.search(normalised)
        if match:
            return SafetyResult(risk="distress", matched=pattern.pattern)
    return SafetyResult(risk="none")


def helplines_from_config(helpline_text: str) -> list[str]:
    """The configured helpline lines (one per non-empty line); empty when nothing is verified."""
    return [line.strip() for line in helpline_text.splitlines() if line.strip()]


def escalation_reply(helplines: list[str]) -> str:
    lines = [
        "I'm really sorry you are feeling this way. You do not have to go through this alone, "
        "and your safety matters most right now.",
    ]
    if helplines:
        lines.append("Please reach out for support now:")
        lines.extend(f"- {h}" for h in helplines)
    else:
        lines.append(NO_HELPLINE_TEXT)
    lines.append(
        "If you are in immediate danger, please go to the nearest hospital emergency department."
    )
    return "\n".join(lines)
