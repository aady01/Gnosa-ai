from __future__ import annotations

from typing import Literal

import pytest

from app.core.config import Settings
from app.providers.embeddings.base import embed_in_batches
from app.providers.embeddings.fake import FakeEmbeddingProvider
from app.providers.llm.fake import FakeLLM
from app.providers.search.base import BlockedDomainError, GuardedSearchProvider
from app.providers.search.fake import FakeSearchProvider, load_pages
from app.schemas.research import ExtractedRecord, ExtractedRecords
from app.schemas.resume import ResumeParsed


def _cos(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


async def test_fake_embeddings_shared_words_are_closer() -> None:
    provider = FakeEmbeddingProvider(dim=64)
    a, b, c = await provider.embed(
        ["python backend developer", "python backend engineer", "garden flowers"],
        input_type="document",
    )
    assert _cos(a, b) > _cos(a, c)


def test_embedding_dim() -> None:
    assert FakeEmbeddingProvider(dim=32).dim == 32


async def test_embed_in_batches_splits_by_batch_size() -> None:
    class CountingFake(FakeEmbeddingProvider):
        def __init__(self, dim: int) -> None:
            super().__init__(dim)
            self.batch_sizes: list[int] = []

        async def embed(
            self, texts: list[str], *, input_type: Literal["document", "query"]
        ) -> list[list[float]]:
            self.batch_sizes.append(len(texts))
            return await super().embed(texts, input_type=input_type)

    provider = CountingFake(dim=8)
    vectors = await embed_in_batches(
        provider,
        [f"text {index}" for index in range(7)],
        batch_size=3,
        input_type="document",
    )
    assert len(vectors) == 7
    assert provider.batch_sizes == [3, 3, 1]


async def test_fake_llm_unknown_schema_raises() -> None:
    from app.schemas.common import Strict

    class Unknown(Strict):
        value: int

    with pytest.raises(LookupError):
        await FakeLLM().complete_structured(role="extraction", system="s", user="u", schema=Unknown)


async def test_fake_llm_resume_responder() -> None:
    result = await FakeLLM().complete_structured(
        role="extraction", system="s", user="u", schema=ResumeParsed
    )
    assert result.parsed.skills


async def test_fake_llm_extraction_reads_page_url() -> None:
    page = load_pages()[0]
    result = await FakeLLM().complete_structured(
        role="extraction",
        system="s",
        user=f"PAGE_URL: {page.url}\nbody",
        schema=ExtractedRecords,
    )
    assert len(result.parsed.records) == len(page.records)


def test_fake_page_snippets_are_verbatim() -> None:
    def norm(text: str) -> str:
        return " ".join(text.split()).lower()

    pages = load_pages()
    assert 6 <= len(pages) <= 8
    for page in pages:
        body = norm(page.body)
        for record in page.records:
            assert norm(record.evidence_snippet) in body, (page.url, record.evidence_snippet)


async def test_guarded_search_blocks_domains() -> None:
    guarded = GuardedSearchProvider(FakeSearchProvider(), ("example.org",))
    hits = await guarded.search("Acme Robotics backend", limit=10)
    assert hits == []
    with pytest.raises(BlockedDomainError):
        await guarded.fetch("https://interviews.example.org/acme-robotics/dsa-questions")


async def test_fake_search_returns_hits() -> None:
    hits = await FakeSearchProvider().search("Acme Robotics backend interview", limit=5)
    assert hits
    assert all(h.url.startswith("https://") for h in hits)


def test_anthropic_without_key_raises() -> None:
    with pytest.raises(ValueError):
        Settings(_env_file=None, database_url="x", redis_url="y", llm_provider="anthropic")  # type: ignore[arg-type]


def test_extracted_record_min_length() -> None:
    with pytest.raises(ValueError):
        ExtractedRecord(
            record_type="question",
            text="short",
            evidence_snippet="ok snippet here",
            confidence=0.5,
        )
