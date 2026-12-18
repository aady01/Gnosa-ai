from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Literal

import httpx
from redis.asyncio import from_url

from app.core.config import Settings, get_settings
from app.db.session import get_sessionmaker
from app.providers.embeddings.base import EmbeddingProvider
from app.providers.embeddings.factory import get_embedding_provider
from app.providers.llm.fake import FakeLLM
from app.providers.search.base import (
    FetchedPage,
    GuardedSearchProvider,
    SearchHit,
)
from app.providers.search.fake import FakeSearchProvider
from app.providers.storage.local import LocalStorage
from tests.fixtures.make_fixtures import write_fixtures


class CountingEmbeddingProvider:
    def __init__(self, inner: EmbeddingProvider) -> None:
        self._inner = inner
        self.batch_sizes: list[int] = []

    @property
    def dim(self) -> int:
        return self._inner.dim

    async def embed(
        self, texts: list[str], *, input_type: Literal["document", "query"]
    ) -> list[list[float]]:
        self.batch_sizes.append(len(texts))
        return await self._inner.embed(texts, input_type=input_type)


class CountingSearchProvider:
    def __init__(self, inner: Any) -> None:
        self._inner = inner
        self.search_calls = 0
        self.fetch_calls = 0

    async def search(self, query: str, *, limit: int) -> list[SearchHit]:
        self.search_calls += 1
        hits: list[SearchHit] = await self._inner.search(query, limit=limit)
        return hits

    async def fetch(self, url: str) -> FetchedPage:
        self.fetch_calls += 1
        page: FetchedPage = await self._inner.fetch(url)
        return page


def make_runtime(
    *,
    settings: Settings | None = None,
    storage_dir: Path | None = None,
    llm: FakeLLM | None = None,
    now: Any = None,
) -> dict[str, Any]:
    settings = settings or get_settings()
    search = CountingSearchProvider(
        GuardedSearchProvider(FakeSearchProvider(), tuple(settings.blocked_domain_list))
    )
    runtime: dict[str, Any] = {
        "settings": settings,
        "sessionmaker": get_sessionmaker(),
        "llm": llm or FakeLLM(),
        "embedder": get_embedding_provider(settings),
        "search": search,
        "storage": LocalStorage(str(storage_dir or "data/test-uploads")),
        "redis": from_url(settings.redis_url),  # type: ignore[no-untyped-call]
    }
    if now is not None:
        runtime["now"] = now
    return runtime


def fixture_files(tmp_path: Path) -> dict[str, Path]:
    return write_fixtures(tmp_path / "fixtures")


async def upload_resume(client: httpx.AsyncClient, pdf: Path) -> dict[str, Any]:
    response = await client.post(
        "/v1/resumes",
        files={"file": ("resume.pdf", pdf.read_bytes(), "application/pdf")},  # noqa: ASYNC240
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def create_analysis(
    client: httpx.AsyncClient,
    resume_id: str,
    *,
    company: str = "Acme Robotics",
    role_title: str = "Senior Backend Engineer",
    jd_text: str,
    force_refresh: bool = False,
) -> uuid.UUID:
    response = await client.post(
        "/v1/analyses",
        json={
            "resume_id": resume_id,
            "company": company,
            "role_title": role_title,
            "jd_text": jd_text,
            "force_refresh": force_refresh,
        },
    )
    assert response.status_code == 202, response.text
    return uuid.UUID(response.json()["id"])
