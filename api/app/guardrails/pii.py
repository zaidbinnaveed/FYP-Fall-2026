"""PII scrubbing (CLAUDE.md, SDS SD6 msg 10 ``scrub_pii``).

Removes e-mail addresses, CNIC numbers, phone numbers (Pakistani mobile/landline formats and
international numbers) and self-introduced names before text is stored or sent to any external
API. Replacement tokens keep the sentence readable for the LLM: ``[EMAIL]``, ``[CNIC]``,
``[PHONE]``, ``[NAME]``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# CNIC: 12345-1234567-1 (13 digits, dashes or spaces optional).
_CNIC = re.compile(r"(?<!\d)\d{5}[-\s]?\d{7}[-\s]?\d(?!\d)")

_PHONE_PATTERNS = (
    # Pakistani mobile: +92 3xx xxxxxxx, 0092-3xx-xxxxxxx, 92 3xx..., 03xx-xxxxxxx.
    re.compile(r"(?<![\d+])(?:\+92|0092|92)[\s.-]?\(?3\d{2}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)"),
    re.compile(r"(?<!\d)03\d{2}[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)"),
    # Pakistani landline: +92 21 1234 5678, 021-12345678, (021) 3456 7890.
    re.compile(
        r"(?<![\d+])(?:\+92|0092)[\s.-]?\(?[1-9]\d{1,3}\)?[\s.-]?\d{3,4}[\s.-]?\d{3,4}(?!\d)"
    ),
    re.compile(r"(?<!\d)\(?0[1-9]\d{1,3}\)?[\s.-]?\d{3,4}[\s.-]?\d{4}(?!\d)"),
    # Any other international number: +, then 8-15 digits with separators.
    re.compile(r"(?<![\d\w])\+\d(?:[\s.-]?\d){7,14}(?!\d)"),
    # A bare run of 10-13 digits is treated as a phone number too.
    re.compile(r"(?<!\d)\d{10,13}(?!\d)"),
)

_NAME_WORD = r"[A-Z][a-zA-Z'\-]+"
# "my name is ali khan", "name: Ali", "mera naam Ali Khan hai" (any case after the cue).
_NAME_CUES = (
    re.compile(
        r"(?i:\b(?:my\s+name\s+is|my\s+name's|name\s*:|call\s+me|mera\s+naam|mera\s+nam|"
        r"meri\s+naam)\s+)((?:[A-Za-z'\-]+)(?:\s+(?!hai\b|hoon\b|hun\b|and\b|aur\b)"
        r"[A-Za-z'\-]+){0,2})"
    ),
    # "I am Ali", "I'm Sara Khan": only a Capitalised word counts as a name, so "I am worried" is
    # left alone.
    re.compile(
        r"(?i:\b(?:i\s+am|i'm)\s+)"
        rf"((?!(?:Not|Very|So|Really|Also|Just|Still|Feeling|Worried|Scared|Afraid|Sad|Fine|Ok|"
        rf"Okay|A|An|The|In|At|On|From|Here|Going|Trying|Looking|Asking|Sorry|Unable|Confused|"
        rf"Tired|Sick|Ill|Happy|Glad|Curious|Interested|Done|Back|Your|My|Using|Currently|"
        rf"Diagnosed|Taking)\b){_NAME_WORD}(?:\s+{_NAME_WORD}){{0,2}})"
    ),
)


@dataclass(frozen=True)
class ScrubResult:
    text: str
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def changed(self) -> bool:
        return any(self.counts.values())


def scrub_pii(text: str) -> ScrubResult:
    counts: dict[str, int] = {"email": 0, "cnic": 0, "phone": 0, "name": 0}

    def sub(pattern: re.Pattern[str], token: str, kind: str, value: str) -> str:
        new, n = pattern.subn(token, value)
        counts[kind] += n
        return new

    out = sub(_EMAIL, "[EMAIL]", "email", text)
    out = sub(_CNIC, "[CNIC]", "cnic", out)
    for pattern in _PHONE_PATTERNS:
        out = sub(pattern, "[PHONE]", "phone", out)
    for pattern in _NAME_CUES:
        out, n = pattern.subn(lambda m: m.group(0)[: m.start(1) - m.start(0)] + "[NAME]", out)
        counts["name"] += n
    return ScrubResult(text=out, counts=counts)
