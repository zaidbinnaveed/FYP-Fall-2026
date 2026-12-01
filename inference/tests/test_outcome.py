"""SRS Appendix B outcome mapping, at and around both boundaries (tau - m, tau + m)."""

from __future__ import annotations

import pytest

from inference_service.outcome import map_outcome

TAU, M = 0.4, 0.05


@pytest.mark.parametrize(
    ("p", "expected"),
    [
        (TAU + M, "oscc_suspected"),  # p >= tau + m
        (0.45000001, "oscc_suspected"),
        (1.0, "oscc_suspected"),
        (0.44999999, "inconclusive"),  # just below tau + m
        (TAU, "inconclusive"),
        (TAU - M, "inconclusive"),  # tau - m <= p
        (0.34999999, "non_oscc"),  # just below tau - m
        (0.0, "non_oscc"),
    ],
)
def test_outcome_boundaries(p: float, expected: str) -> None:
    assert map_outcome(p, TAU, M) == expected


def test_boundaries_use_the_same_floating_point_sum_as_the_rule() -> None:
    tau, m = 0.3926690057625011, 0.05
    assert map_outcome(tau + m, tau, m) == "oscc_suspected"
    assert map_outcome(tau - m, tau, m) == "inconclusive"


def test_zero_margin_has_no_inconclusive_band() -> None:
    assert map_outcome(0.5, 0.5, 0.0) == "oscc_suspected"
    assert map_outcome(0.4999, 0.5, 0.0) == "non_oscc"
