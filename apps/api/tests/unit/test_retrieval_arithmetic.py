from __future__ import annotations

from datetime import date

import pytest

from app.retrieval.hybrid import apply_recency, fuse, rrf_contribution


def test_rrf_arithmetic() -> None:
    assert rrf_contribution(1) == pytest.approx(1 / 61)
    assert rrf_contribution(None) == 0.0
    assert fuse(1, 1) == pytest.approx(2 / 61)
    assert fuse(1, None) == pytest.approx(1 / 61)
    assert fuse(None, None) == 0.0
    assert fuse(2, 3, k=10) == pytest.approx(1 / 12 + 1 / 13)


def test_fuse_ranks_higher_for_better_positions() -> None:
    assert fuse(1, 1) > fuse(2, 2)
    assert fuse(1, 5) > fuse(5, None)


TODAY = date(2026, 12, 16)


def test_apply_recency_known_date_halves_after_half_life() -> None:
    old = date(2026, 6, 19)
    score = apply_recency(1.0, old, TODAY, half_life_days=180, unknown_weight=0.5)
    assert score == pytest.approx(0.5, abs=0.01)


def test_apply_recency_unknown_date() -> None:
    assert apply_recency(1.0, None, TODAY, half_life_days=180, unknown_weight=0.5) == 0.5


def test_apply_recency_future_date_is_not_penalized() -> None:
    future = date(2027, 6, 1)
    assert apply_recency(1.0, future, TODAY) == pytest.approx(1.0)


def test_apply_recency_recent_is_between() -> None:
    score = apply_recency(2.0, date(2026, 12, 1), TODAY)
    assert 1.8 < score < 2.0
