from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models.interview_record import InterviewRecord
from app.providers.embeddings.base import EmbeddingProvider
from app.retrieval.filters import RetrievalFilters, build_filters


@dataclass(frozen=True)
class RetrievedRecord:
    record: InterviewRecord
    score: float
    rrf_score: float
    vector_rank: int | None
    keyword_rank: int | None
    date_unknown: bool


def rrf_contribution(rank: int | None, k: int = 60) -> float:
    if rank is None:
        return 0.0
    return 1.0 / (k + rank)


def fuse(vector_rank: int | None, keyword_rank: int | None, k: int = 60) -> float:
    return rrf_contribution(vector_rank, k) + rrf_contribution(keyword_rank, k)


def apply_recency(
    rrf: float,
    reported_date: date | None,
    today: date,
    *,
    half_life_days: int | None = None,
    unknown_weight: float | None = None,
) -> float:
    settings = get_settings()
    if half_life_days is None:
        half_life_days = settings.recency_half_life_days
    if unknown_weight is None:
        unknown_weight = settings.unknown_date_weight
    if reported_date is None:
        return rrf * unknown_weight
    age_days = max(0, (today - reported_date).days)
    return float(rrf * 0.5 ** (age_days / half_life_days))


_SQL = """
WITH vec_raw AS MATERIALIZED (
  SELECT id, embedding <=> CAST(:qvec AS vector) AS dist
  FROM interview_records
  WHERE {filters}
  ORDER BY embedding <=> CAST(:qvec AS vector)
  LIMIT :n_vector
),
vec AS (SELECT id, ROW_NUMBER() OVER (ORDER BY dist) AS rnk FROM vec_raw),
kw AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY ts_rank_cd(tsv, q) DESC) AS rnk
  FROM interview_records, websearch_to_tsquery('english', :qtext) AS q
  WHERE tsv @@ q AND {filters}
  ORDER BY ts_rank_cd(tsv, q) DESC
  LIMIT :n_keyword
)
SELECT COALESCE(vec.id, kw.id) AS id,
       vec.rnk AS vector_rank,
       kw.rnk AS keyword_rank,
       CAST(COALESCE(1.0 / (:rrf_k + vec.rnk), 0)
          + COALESCE(1.0 / (:rrf_k + kw.rnk), 0) AS double precision) AS rrf
FROM vec FULL OUTER JOIN kw ON vec.id = kw.id
ORDER BY rrf DESC
LIMIT :fetch_limit
"""


async def hybrid_search(
    session: AsyncSession,
    embedder: EmbeddingProvider,
    *,
    query: str,
    query_vector: Sequence[float] | None = None,
    filters: RetrievalFilters,
    limit: int = 20,
    n_vector: int = 50,
    n_keyword: int = 50,
    rrf_k: int = 60,
    today: date | None = None,
) -> list[RetrievedRecord]:
    settings = get_settings()
    today = today or date.today()
    clause, filter_params = build_filters(filters, today)
    if query_vector is None:
        (embedded_query,) = await embedder.embed([query], input_type="query")
        query_vector = embedded_query
    qvec = "[" + ",".join(f"{value:.8f}" for value in query_vector) + "]"

    ef_search = int(settings.hnsw_ef_search)
    await session.execute(text(f"SET LOCAL hnsw.ef_search = {ef_search}"))
    await session.execute(text("SET LOCAL hnsw.iterative_scan = relaxed_order"))

    params: dict[str, object] = {
        **filter_params,
        "qvec": qvec,
        "qtext": query,
        "n_vector": n_vector,
        "n_keyword": n_keyword,
        "rrf_k": rrf_k,
        "fetch_limit": max(limit * 3, limit),
    }
    rows = (await session.execute(text(_SQL.format(filters=clause)), params)).mappings().all()
    if not rows:
        return []

    ids = [row["id"] for row in rows]
    result = await session.execute(select(InterviewRecord).where(InterviewRecord.id.in_(ids)))
    records = {record.id: record for record in result.scalars().all()}

    retrieved: list[RetrievedRecord] = []
    for row in rows:
        record = records.get(row["id"])
        if record is None:
            continue
        rrf = float(row["rrf"])
        retrieved.append(
            RetrievedRecord(
                record=record,
                score=apply_recency(rrf, record.reported_date, today),
                rrf_score=rrf,
                vector_rank=int(row["vector_rank"]) if row["vector_rank"] is not None else None,
                keyword_rank=(
                    int(row["keyword_rank"]) if row["keyword_rank"] is not None else None
                ),
                date_unknown=record.reported_date is None,
            )
        )
    retrieved.sort(key=lambda item: item.score, reverse=True)
    return retrieved[:limit]
