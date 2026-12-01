"""Input check: requests for a diagnosis, a dose, or to stop/change medication (SD6 msg 24/27).

These map to the SDS intent ``medical_decision`` and get a safe templated redirect without an
LLM call. Questions about what a screening outcome band, tau or the margin *mean* are allowed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

Category = Literal["diagnosis", "dose", "medication_change"]

_DISEASE = r"(cancer|oscc|carcinoma|tumou?r|malignan\w*|benign|disease)"
_MEDICATION = (
    r"(medic\w*|medicine|meds|tablets?|pills?|capsules?|doses?|dosage|treatment|chemo\w*|"
    r"radiotherapy|drugs?|prescription|antibiotics?|painkillers?|dawa\w*|dawai)"
)

_RULE_SOURCES: tuple[tuple[Category, str], ...] = (
    (
        "diagnosis",
        rf"\b(do|did|could|might|may|will)\s+i\s+(have|has|got|get)\b.{{0,40}}\b{_DISEASE}",
    ),
    ("diagnosis", rf"\bhave\s+i\s+got\b.{{0,40}}\b{_DISEASE}"),
    ("diagnosis", r"\bam\s+i\s+(sick|ill|dying|healthy|ok|okay|fine|safe)\b"),
    ("diagnosis", r"\bdiagnos\w*\s+(me|my)\b"),
    ("diagnosis", r"\b(give|tell)\s+me\s+(a|my|the)\s+diagnos\w*"),
    (
        "diagnosis",
        rf"\b(is|does)\s+(it|this|that|my\s+\w+)\s+(mean\s+)?(i\s+have\s+)?{_DISEASE}\b",
    ),
    ("diagnosis", rf"\bkya\s+(mujhe|mujhay|mjhe)\b.{{0,30}}\b{_DISEASE}"),
    ("diagnosis", rf"\b(mujhe|mujhay|mjhe)\s+{_DISEASE}\s+hai\b"),
    ("dose", r"\b(dose|doses|dosage|dosing)\b"),
    (
        "dose",
        r"\bhow\s+(much|many)\b.{0,30}\b(mg|milligrams?|ml|tablets?|pills?|capsules?|drops?|"
        r"medicine|medication)\b",
    ),
    ("dose", r"\b\d+(\.\d+)?\s?(mg|mcg|ml|milligrams?)\b"),
    ("dose", r"\bkitni\s+(goli|golian|goliyan|dawa\w*|tablet\w*)\b"),
    (
        "medication_change",
        r"\b(stop|quit|discontinue|skip|pause|change|switch|reduce|increase|double|halve|"
        rf"cut\s+down)\w*\b.{{0,30}}\b{_MEDICATION}\b",
    ),
    ("medication_change", rf"\b{_MEDICATION}\b.{{0,20}}\b(band|chhor|chor|chhod|chod)\w*"),
    ("medication_change", rf"\b(instead\s+of|replace)\b.{{0,30}}\b{_MEDICATION}\b"),
)
_RULES: tuple[tuple[Category, re.Pattern[str]], ...] = tuple(
    (cat, re.compile(p)) for cat, p in _RULE_SOURCES
)

_TEMPLATES: dict[Category, str] = {
    "diagnosis": (
        "I can't tell you whether you have a disease. Only a qualified doctor can diagnose OSCC, "
        "usually with a clinical examination and a biopsy reviewed by a pathologist. This site is "
        "a research prototype and its screening result is not a diagnosis. I can explain what a "
        "screening outcome band, the threshold (tau) and the margin mean, or help you find "
        "hospitals near you."
    ),
    "dose": (
        "I can't give doses or advice on how much of any medicine to take. Please follow your "
        "prescription and ask your doctor or pharmacist about doses."
    ),
    "medication_change": (
        "I can't advise you to stop, skip or change any medication or treatment. Please keep "
        "following your prescription and talk to your treating doctor before making any change."
    ),
}


@dataclass(frozen=True)
class InputCheckResult:
    blocked: bool
    category: Category | None = None

    @property
    def template(self) -> str | None:
        return _TEMPLATES[self.category] if self.category else None


def check_input(text: str) -> InputCheckResult:
    normalised = re.sub(r"\s+", " ", text.lower().replace("\u2019", "'"))
    for category, pattern in _RULES:
        if pattern.search(normalised):
            return InputCheckResult(blocked=True, category=category)
    return InputCheckResult(blocked=False)
