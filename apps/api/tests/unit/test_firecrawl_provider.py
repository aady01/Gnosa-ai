from __future__ import annotations

from datetime import date
from types import SimpleNamespace
from typing import Any

import pytest

from app.providers.search.firecrawl import FirecrawlSearchProvider


class FakeFirecrawl:
    def __init__(self, scrape_result: Any, search_result: Any = None) -> None:
        self.scrape_result = scrape_result
        self.search_result = search_result

    def scrape(self, url: str, *, formats: list[str]) -> Any:
        return self.scrape_result

    def search(self, query: str, *, limit: int) -> Any:
        return self.search_result


def _provider(client: FakeFirecrawl) -> FirecrawlSearchProvider:
    provider = FirecrawlSearchProvider(api_key="test-key")
    provider._client = lambda: client  # type: ignore[method-assign]
    return provider


async def test_fetch_reads_attribute_metadata_from_sdk_model() -> None:
    metadata = SimpleNamespace(title="Real title", published_time="2026-01-02T03:04:05Z")
    client = FakeFirecrawl(SimpleNamespace(markdown="# Body", metadata=metadata))

    page = await _provider(client).fetch("https://example.com/page")

    assert page.title == "Real title"
    assert page.markdown == "# Body"
    assert page.published_at == date(2026, 1, 2)


async def test_fetch_reads_dict_metadata_with_camel_case() -> None:
    metadata = {"title": "Dict title", "publishedTime": "2025-12-31"}
    client = FakeFirecrawl(SimpleNamespace(markdown="body", metadata=metadata))

    page = await _provider(client).fetch("https://example.com/fallback")

    assert page.title == "Dict title"
    assert page.published_at == date(2025, 12, 31)


@pytest.mark.parametrize("meta", [{"title": "Dict title"}, SimpleNamespace(title="Obj title")])
async def test_search_reads_metadata_title_and_date(meta: Any) -> None:
    item = SimpleNamespace(url="https://example.com/a", metadata=meta, metadata_title="")
    client = FakeFirecrawl(SimpleNamespace(), SimpleNamespace(web=[item]))

    hits = await _provider(client).search("query", limit=3)

    assert len(hits) == 1
    assert hits[0].url == "https://example.com/a"
    assert hits[0].title in {"Dict title", "Obj title"}
