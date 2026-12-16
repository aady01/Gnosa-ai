from __future__ import annotations

from app.pipeline.stages.verify import _clean_gap
from app.providers.llm.fake_data import SAMPLE_RESUME_TEXT, sample_gap_analysis


def test_clean_gap_keeps_only_grounded_bullets_and_evidence() -> None:
    gap = sample_gap_analysis()
    gap.bullet_suggestions.append(
        type(gap.bullet_suggestions[0])(
            original="Invented bullet not in the resume",
            suggested="Something",
            reason="Test",
        )
    )
    gap.skills[0].resume_evidence = "Built a payment service in Python"
    gap.skills[1].resume_evidence = "Phantom evidence string"

    cleaned = _clean_gap(gap, SAMPLE_RESUME_TEXT)
    assert [s.original for s in cleaned.bullet_suggestions] == [
        "Built a payment service in Python handling 2M transactions per day"
    ]
    assert cleaned.skills[0].resume_evidence == "Built a payment service in Python"
    assert cleaned.skills[1].resume_evidence is None


def test_clean_gap_normalizes_whitespace() -> None:
    gap = sample_gap_analysis()
    gap.bullet_suggestions[
        0
    ].original = "Built   a payment service in Python\nhandling 2M transactions per day"
    cleaned = _clean_gap(gap, SAMPLE_RESUME_TEXT)
    assert len(cleaned.bullet_suggestions) == 1
