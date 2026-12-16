from __future__ import annotations

import math
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date

from app.core.config import get_settings


@dataclass(frozen=True)
class Representative:
    cluster_id: uuid.UUID
    company_norm: str
    embedding: list[float]


@dataclass
class DedupableRecord:
    company_norm: str
    confidence: float
    reported_date: date | None
    embedding: list[float]
    cluster_id: uuid.UUID | None = field(default=None)


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def assign_clusters(
    new_records: list[DedupableRecord],
    existing_representatives: list[Representative],
    threshold: float | None = None,
) -> dict[int, uuid.UUID]:
    if threshold is None:
        threshold = get_settings().dedup_threshold
    representatives = list(existing_representatives)
    assigned: dict[int, uuid.UUID] = {}

    def sort_key(index: int) -> tuple[float, float]:
        record = new_records[index]
        stamp = record.reported_date.toordinal() if record.reported_date else 0
        return (-record.confidence, -stamp)

    for index in sorted(range(len(new_records)), key=sort_key):
        record = new_records[index]
        best: Representative | None = None
        best_similarity = -1.0
        for rep in representatives:
            if rep.company_norm != record.company_norm:
                continue
            similarity = cosine(record.embedding, rep.embedding)
            if similarity >= threshold and similarity > best_similarity:
                best = rep
                best_similarity = similarity
        if best is not None:
            cluster_id = best.cluster_id
        else:
            cluster_id = uuid.uuid4()
            representatives.append(
                Representative(cluster_id, record.company_norm, record.embedding)
            )
        record.cluster_id = cluster_id
        assigned[index] = cluster_id
    return assigned
