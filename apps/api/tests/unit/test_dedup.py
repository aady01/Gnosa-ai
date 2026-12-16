from __future__ import annotations

import uuid
from datetime import date

from app.services.dedup import DedupableRecord, Representative, assign_clusters, cosine


def _record(
    confidence: float,
    embedding: list[float],
    *,
    company: str = "acme",
    reported: date | None = date(2026, 1, 1),
) -> DedupableRecord:
    return DedupableRecord(
        company_norm=company,
        confidence=confidence,
        reported_date=reported,
        embedding=embedding,
    )


def test_cosine() -> None:
    assert cosine([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert cosine([1.0, 0.0], [0.0, 1.0]) == 0.0


def test_near_duplicates_share_a_cluster() -> None:
    a = _record(0.9, [1.0, 0.0])
    b = _record(0.8, [0.99, 0.05])
    clusters = assign_clusters([b, a], [], threshold=0.9)
    assert clusters[0] == clusters[1]


def test_different_company_does_not_join() -> None:
    existing = Representative(uuid.uuid4(), "acme", [1.0, 0.0])
    other = _record(0.9, [1.0, 0.0], company="globex")
    clusters = assign_clusters([other], [existing], threshold=0.9)
    assert clusters[0] != existing.cluster_id


def test_joins_existing_representative() -> None:
    existing = Representative(uuid.uuid4(), "acme", [1.0, 0.0])
    record = _record(0.9, [0.99, 0.01])
    clusters = assign_clusters([record], [existing], threshold=0.9)
    assert clusters[0] == existing.cluster_id


def test_far_records_get_new_clusters() -> None:
    a = _record(0.9, [1.0, 0.0])
    b = _record(0.8, [0.0, 1.0])
    clusters = assign_clusters([a, b], [], threshold=0.9)
    assert clusters[0] != clusters[1]


def test_new_cluster_ids_are_unique_uuids() -> None:
    a = _record(0.9, [1.0, 0.0])
    clusters = assign_clusters([a], [], threshold=0.9)
    assert isinstance(clusters[0], uuid.UUID)
