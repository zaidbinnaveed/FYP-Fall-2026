"""Outcome mapping, exactly SRS Appendix B (CLAUDE.md section 3, Safety)."""

from __future__ import annotations

from typing import Literal

Outcome = Literal["oscc_suspected", "inconclusive", "non_oscc"]


def map_outcome(probability: float, threshold: float, margin: float) -> Outcome:
    """``oscc_suspected`` if p >= tau + m; ``inconclusive`` if tau - m <= p < tau + m;
    ``non_oscc`` if p < tau - m."""
    if probability >= threshold + margin:
        return "oscc_suspected"
    if probability >= threshold - margin:
        return "inconclusive"
    return "non_oscc"
