from __future__ import annotations

import hashlib
from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models.interview_record import InterviewRecord
from app.db.models.source import Source
from app.providers.embeddings.fake import FakeEmbeddingProvider
from app.retrieval.filters import RetrievalFilters
from app.retrieval.hybrid import hybrid_search
from app.schemas.enums import LevelBand, RecordType, RoleFamily, RoundType

TODAY = date(2026, 12, 16)
ACME = "acme"


def _filters(**overrides: object) -> RetrievalFilters:
    values: dict[str, object] = {
        "company_norm": ACME,
        "role_families": [RoleFamily.BACKEND, RoleFamily.GENERIC_SWE],
        "level_bands": [LevelBand.MID, LevelBand.UNKNOWN],
        "since": TODAY - timedelta(days=365),
    }
    values.update(overrides)
    return RetrievalFilters(**values)  # type: ignore[arg-type]


async def _source(session: AsyncSession, name: str) -> Source:
    source = Source(
        url=f"https://{name}.example.com/page",
        domain=f"{name}.example.com",
        content_hash=hashlib.sha256(name.encode()).hexdigest(),
    )
    session.add(source)
    await session.flush()
    return source


async def _record(
    session: AsyncSession,
    source: Source,
    text: str,
    embedding: list[float] | None = None,
    *,
    company: str = ACME,
    family: RoleFamily = RoleFamily.BACKEND,
    level: LevelBand = LevelBand.MID,
    round_type: RoundType | None = RoundType.CODING,
    reported: date | None = None,
    topics: list[str] | None = None,
) -> InterviewRecord:
    if embedding is None:
        (embedding,) = await FakeEmbeddingProvider(get_settings().embedding_dim).embed(
            [text], input_type="document"
        )
    record = InterviewRecord(
        source_id=source.id,
        company_norm=company,
        role_family=family,
        level_band=level,
        record_type=RecordType.QUESTION,
        round_type=round_type,
        text=text,
        text_hash=hashlib.sha256(f"{company}:{text}".encode()).hexdigest(),
        topic_keys=topics or [],
        evidence_snippet=text[:200],
        reported_date=reported,
        confidence=0.8,
        embedding=embedding,
    )
    session.add(record)
    await session.flush()
    return record


async def test_company_filter_isolates_other_companies(db_session: AsyncSession) -> None:
    source = await _source(db_session, "iso")
    await _record(db_session, source, "Acme answer about caching", company=ACME)
    await _record(db_session, source, "Globex answer about caching", company="globex")

    results = await hybrid_search(
        db_session,
        FakeEmbeddingProvider(get_settings().embedding_dim),
        query="caching",
        filters=_filters(),
        today=TODAY,
    )
    assert results
    assert {r.record.company_norm for r in results} == {ACME}


async def test_role_and_level_filters(db_session: AsyncSession) -> None:
    source = await _source(db_session, "role")
    await _record(
        db_session,
        source,
        "backend caching intern",
        family=RoleFamily.BACKEND,
        level=LevelBand.INTERN,
    )
    await _record(
        db_session, source, "frontend caching mid", family=RoleFamily.FRONTEND, level=LevelBand.MID
    )
    await _record(
        db_session, source, "backend caching mid", family=RoleFamily.BACKEND, level=LevelBand.MID
    )

    results = await hybrid_search(
        db_session,
        FakeEmbeddingProvider(get_settings().embedding_dim),
        query="caching",
        filters=_filters(),
        today=TODAY,
    )
    assert len(results) == 1
    assert results[0].record.text == "backend caching mid"


async def test_recency_cutoff_and_unknown_dates(db_session: AsyncSession) -> None:
    source = await _source(db_session, "recency")
    await _record(db_session, source, "caching old", reported=TODAY - timedelta(days=800))
    await _record(db_session, source, "caching recent", reported=TODAY - timedelta(days=10))
    await _record(db_session, source, "caching unknown", reported=None)

    results = await hybrid_search(
        db_session,
        FakeEmbeddingProvider(get_settings().embedding_dim),
        query="caching",
        filters=_filters(),
        today=TODAY,
    )
    texts = {r.record.text for r in results}
    assert "caching old" not in texts
    assert "caching recent" in texts
    unknown = [r for r in results if r.record.text == "caching unknown"]
    assert unknown and unknown[0].date_unknown is True


async def test_keyword_only_hit(db_session: AsyncSession) -> None:
    provider = FakeEmbeddingProvider(get_settings().embedding_dim)
    (far,) = await provider.embed(["gardening tips"], input_type="document")
    (near,) = await provider.embed(["code comprehension"], input_type="query")
    source = await _source(db_session, "kw")
    await _record(db_session, source, "code comprehension exercise in the loop", embedding=far)
    await _record(db_session, source, "unrelated interview memory", embedding=near)

    results = await hybrid_search(
        db_session,
        provider,
        query='"code comprehension"',
        filters=_filters(),
        today=TODAY,
    )
    hit = next(r for r in results if "code comprehension" in r.record.text)
    assert hit.keyword_rank == 1
    assert hit.vector_rank is None or hit.vector_rank >= 2


async def test_vector_only_hit(db_session: AsyncSession) -> None:
    provider = FakeEmbeddingProvider(get_settings().embedding_dim)
    (query_embedding,) = await provider.embed(["graph algorithms"], input_type="query")
    source = await _source(db_session, "vec")
    await _record(
        db_session,
        source,
        "gardening tips for spring",
        embedding=query_embedding,
        topics=["dsa_graphs"],
    )

    results = await hybrid_search(
        db_session,
        provider,
        query="graph algorithms",
        filters=_filters(record_types=[RecordType.QUESTION]),
        today=TODAY,
    )
    match = [r for r in results if r.record.text == "gardening tips for spring"]
    assert match
    assert match[0].keyword_rank is None
    assert match[0].vector_rank is not None


async def test_both_lists_rank_above_one_list(db_session: AsyncSession) -> None:
    source = await _source(db_session, "fusion")
    both = await _record(db_session, source, "caching interview question")
    single = await _record(
        db_session, source, "caching", embedding=[0.0] * get_settings().embedding_dim
    )

    results = await hybrid_search(
        db_session,
        FakeEmbeddingProvider(get_settings().embedding_dim),
        query="caching interview",
        filters=_filters(),
        today=TODAY,
    )
    ids = [r.record.id for r in results]
    assert ids.index(both.id) < ids.index(single.id)


async def test_limit_is_respected(db_session: AsyncSession) -> None:
    source = await _source(db_session, "limit")
    for index in range(5):
        await _record(db_session, source, f"caching question {index}")

    results = await hybrid_search(
        db_session,
        FakeEmbeddingProvider(get_settings().embedding_dim),
        query="caching question",
        filters=_filters(),
        limit=2,
        today=TODAY,
    )
    assert len(results) == 2


async def test_special_characters_in_query_do_not_break(db_session: AsyncSession) -> None:
    source = await _source(db_session, "special")
    await _record(db_session, source, "c++ memory management")
    results = await hybrid_search(
        db_session,
        FakeEmbeddingProvider(get_settings().embedding_dim),
        query='C++ (advanced) & "memory" -safe OR :',
        filters=_filters(),
        today=TODAY,
    )
    assert isinstance(results, list)


async def test_precomputed_query_vector_skips_embedder(db_session: AsyncSession) -> None:
    source = await _source(db_session, "precomputed")
    await _record(db_session, source, "caching question")

    class _NoEmbedProvider:
        @property
        def dim(self) -> int:
            return get_settings().embedding_dim

        async def embed(self, texts: list[str], *, input_type: str) -> list[list[float]]:
            raise AssertionError("embedder should not be called with a precomputed vector")

    helper = FakeEmbeddingProvider(get_settings().embedding_dim)
    (query_vector,) = await helper.embed(["caching"], input_type="query")
    results = await hybrid_search(
        db_session,
        _NoEmbedProvider(),  # type: ignore[arg-type]
        query="caching",
        query_vector=query_vector,
        filters=_filters(),
        today=TODAY,
    )
    assert [r.record.text for r in results] == ["caching question"]


async def test_topic_filter_uses_array_overlap(db_session: AsyncSession) -> None:
    source = await _source(db_session, "topics")
    await _record(db_session, source, "heaps question", topics=["dsa_heaps"])
    await _record(db_session, source, "trees question", topics=["dsa_trees"])

    results = await hybrid_search(
        db_session,
        FakeEmbeddingProvider(get_settings().embedding_dim),
        query="question",
        filters=_filters(topic_keys=["dsa_heaps"]),
        today=TODAY,
    )
    assert [r.record.text for r in results] == ["heaps question"]
