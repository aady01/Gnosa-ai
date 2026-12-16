from __future__ import annotations

import math

import pytest

from app.schemas.enums import PriorityBucket
from app.services import scoring


def test_evidence_score_bounds() -> None:
    assert scoring.evidence_score(0) == 0.0
    assert scoring.evidence_score(6) == pytest.approx(1.0)
    assert scoring.evidence_score(60) == pytest.approx(1.0)
    assert 0.0 < scoring.evidence_score(1) < 1.0


@pytest.mark.parametrize(
    ("in_jd", "role_prior", "n_sources", "gap", "expected"),
    [
        (False, 0.0, 0, 0.0, pytest.approx(0.0)),
        (True, 0.0, 0, 0.0, pytest.approx(0.35 * 0.6)),
        (True, 0.0, 0, 1.0, pytest.approx(0.35 * 1.4)),
        (False, 1.0, 0, 1.0, pytest.approx(0.25 * 1.4)),
        (False, 0.0, 6, 0.0, pytest.approx(0.40 * 0.6)),
        (True, 1.0, 6, 0.0, pytest.approx(1.0 * 0.6)),
        (True, 1.0, 6, 1.0, pytest.approx(1.0)),
        (True, 0.5, 3, 0.5, pytest.approx(0.35 + 0.125 + 0.40 * math.log1p(3) / math.log1p(6))),
        (False, 0.2, 2, 0.5, pytest.approx((0.05 + 0.40 * math.log1p(2) / math.log1p(6)) * 1.0)),
        (False, 0.0, 0, 0.5, pytest.approx(0.0)),
        (True, 0.3, 10, 0.0, pytest.approx((0.35 + 0.075 + 0.40) * 0.6)),
        (
            True,
            0.7,
            2,
            1.0,
            pytest.approx(1.0),
        ),
        (False, 0.9, 1, 0.2, pytest.approx((0.225 + 0.40 * math.log1p(1) / math.log1p(6)) * 0.76)),
    ],
)
def test_priority_table(
    in_jd: bool, role_prior: float, n_sources: int, gap: float, expected: object
) -> None:
    assert scoring.priority(in_jd, role_prior, n_sources, gap) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0.66, PriorityBucket.HIGH),
        (0.9, PriorityBucket.HIGH),
        (0.659, PriorityBucket.MEDIUM),
        (0.33, PriorityBucket.MEDIUM),
        (0.329, PriorityBucket.LOW),
        (0.0, PriorityBucket.LOW),
    ],
)
def test_bucket_boundaries(value: float, expected: PriorityBucket) -> None:
    assert scoring.bucket(value) == expected


def test_est_hours() -> None:
    assert scoring.est_hours(10, 0.0) == 5.0
    assert scoring.est_hours(10, 1.0) == 15.0
    assert scoring.est_hours(3, 0.5) == 3.0


def test_confidence() -> None:
    assert scoring.confidence(False, 0, 0.0) == 0.5
    assert scoring.confidence(True, 0, 0.0) == 0.8
    assert scoring.confidence(True, 5, 0.9) == pytest.approx(0.81)
    assert scoring.confidence(False, 1, 1.0) == pytest.approx(0.5)


def test_resume_strength() -> None:
    assert scoring.resume_strength(True, True, 0.0) == 1.0
    assert scoring.resume_strength(False, True, 0.0) == 0.6
    assert scoring.resume_strength(False, False, 0.25) == 0.0
    assert scoring.resume_strength(False, False, 0.60) == 1.0
    assert scoring.gap_from_strength(1.0) == 0.0
    assert scoring.gap_from_strength(0.0) == 1.0
