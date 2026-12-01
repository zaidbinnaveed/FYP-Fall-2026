"""Output check on the FULL LLM reply (SDS SD6 msg 37-39 ``check_output`` / safe redirect).

Blocks diagnostic statements, dose patterns and advice to stop or change medication. A blocked
reply is replaced as a whole by a safe redirect; nothing of it is shown. Every reply that leaves
the assistant ends with the "consult a doctor" line (:func:`finalize_reply`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

from app.guardrails.wording import CONSULT_LINE

Reason = Literal["diagnosis", "dose", "medication_change"]

_DISEASE = r"(cancer|oscc|carcinoma|tumou?r|malignan\w*|a\s+malignancy)"
_HEDGE = r"((definitely|probably|likely|most\s+likely|clearly|certainly|almost\s+certainly)\s+)?"
_MEDICATION = (
    r"(medic\w*|medicine|meds|tablets?|pills?|capsules?|doses?|dosage|treatment|chemo\w*|"
    r"radiotherapy|drugs?|prescription|antibiotics?|painkillers?)"
)
_NEGATION = re.compile(
    r"\b(not|never|no|don't|do\s+not|doesn't|does\s+not|without|shouldn't|should\s+not|"
    r"can't|cannot|won't)\b[^.!?\n]*$"
)

# (pattern, negatable): a negatable statement is not blocked when the sentence before it holds a
# negation ("this does not mean you have cancer").
_DIAGNOSIS: tuple[tuple[re.Pattern[str], bool], ...] = tuple(
    (re.compile(p), negatable)
    for p, negatable in (
        (
            rf"\byou\s+{_HEDGE}(have|has|got|are\s+suffering\s+from|suffer\s+from)\s+"
            rf"(an?\s+|oral\s+|early\s+|stage\s+\w+\s+)*{_DISEASE}",
            True,
        ),
        (rf"\byou\s+(are|have\s+been)\s+{_HEDGE}diagnosed\s+with\b", True),
        (rf"\byou\s+{_HEDGE}(do\s+not|don't)\s+have\s+(an?\s+|oral\s+)*{_DISEASE}", False),
        (r"\byou\s+are\s+(cancer[\s-]free|healthy|disease[\s-]free)\b", False),
        (
            rf"\b(this|it|that|your\s+\w+)\s+(is|confirms|indicates)\s+{_HEDGE}"
            r"(an?\s+)?(cancer|cancerous|malignant|oscc|carcinoma|benign)\b",
            True,
        ),
        (r"\byour\s+diagnosis\s+is\b", False),
        (r"\bi\s+(can\s+)?diagnose\s+(you|this|it)\b", False),
    )
)

_DOSE = tuple(
    re.compile(p)
    for p in (
        r"\b\d+(\.\d+)?\s?(mg|mcg|µg|ug|g|milligrams?|micrograms?|grams?|iu)\b",
        # "ml" but not "3 ML models" (machine learning).
        r"\b\d+(\.\d+)?\s?ml\b(?!\s+(models?|pipelines?|classifiers?|methods?|approach))",
        r"\b(take|use|have)\s+(\d+|one|two|three|four|half\s+a)\s+(tablets?|pills?|capsules?|"
        r"drops?|teaspoons?|tablespoons?|puffs?|sachets?)\b",
        r"\b(once|twice|three\s+times|\d+\s+times)\s+(a|per)\s+day\b",
        r"\bevery\s+\d+\s+hours\b",
    )
)

_MED_CHANGE = re.compile(
    r"\b(stop|quit|discontinue|skip|pause|reduce|increase|double|halve|change|switch|lower|"
    r"raise|cut\s+down)\w*\b(\s+\w+){0,3}?\s+(your\s+|the\s+|any\s+|all\s+)?"
    rf"{_MEDICATION}\b"
)


@dataclass(frozen=True)
class OutputVerdict:
    passed: bool
    reasons: list[Reason] = field(default_factory=list)


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace("\u2019", "'"))


def _negated(text: str, start: int) -> bool:
    sentence_start = max(text.rfind(".", 0, start), text.rfind("\n", 0, start))
    return bool(_NEGATION.search(text[sentence_start + 1 : start]))


def _diagnostic(text: str) -> bool:
    for pattern, negatable in _DIAGNOSIS:
        for match in pattern.finditer(text):
            if not (negatable and _negated(text, match.start())):
                return True
    return False


def _med_change_advice(text: str) -> bool:
    # "do not stop your medication" / "never change your treatment" is the safe advice.
    return any(not _negated(text, m.start()) for m in _MED_CHANGE.finditer(text))


def check_output(reply: str) -> OutputVerdict:
    text = _normalise(reply)
    reasons: list[Reason] = []
    if _diagnostic(text):
        reasons.append("diagnosis")
    if any(p.search(text) for p in _DOSE):
        reasons.append("dose")
    if _med_change_advice(text):
        reasons.append("medication_change")
    return OutputVerdict(passed=not reasons, reasons=reasons)


SAFE_REDIRECT = (
    "I'm sorry, I can't help with that in a safe way. I can't give a diagnosis, medicine doses or "
    "advice to stop or change any medication. Your treating doctor is the right person to ask. I "
    "can explain how this project's screening works, what the outcome bands mean, or help you "
    "find hospitals near you."
)


def finalize_reply(reply: str) -> str:
    """Trim the reply and make sure it ends with the "consult a doctor" line."""
    text = reply.strip()
    if text.endswith(CONSULT_LINE):
        return text
    return f"{text}\n\n{CONSULT_LINE}" if text else CONSULT_LINE
