"""Fixed user-facing wording for the assistant.

``DISCLAIMER`` is identical to ``disclaimer`` in ``frontend/src/strings.ts`` (NFR-SAF-01) and
``OUTCOME_TEXT`` to the SRS Appendix B "Text shown to the user" column; tests compare them with
those files so the two never drift apart.
"""

from __future__ import annotations

from typing import Final, Literal

Outcome = Literal["oscc_suspected", "inconclusive", "non_oscc"]

DISCLAIMER: Final = (
    "This is a research prototype and screening aid. It is not a medical device and does not give "
    "a diagnosis. Do not use it to make clinical decisions; always consult a qualified doctor."
)

OUTCOME_TEXT: Final[dict[Outcome, str]] = {
    "oscc_suspected": "Features suggestive of OSCC detected — medical review recommended.",
    "inconclusive": "Inconclusive — medical review recommended.",
    "non_oscc": (
        "No OSCC features detected by the model — this is not a diagnosis; consult a doctor if "
        "symptoms persist."
    ),
}

CONSULT_LINE: Final = (
    "Please consult a qualified doctor about your health; this assistant does not give a "
    "diagnosis or medical advice."
)

HOSPITALS_OFFER: Final = "Would you like to find hospitals near you?"

NO_HELPLINE_TEXT: Final = (
    "Please contact your local emergency services or a trusted person near you right now."
)
