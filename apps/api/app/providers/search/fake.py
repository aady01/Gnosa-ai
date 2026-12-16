from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from app.providers.search.base import FetchedPage, SearchHit
from app.providers.search.fake_data import FakePage, _parse

PAGES_DIR = Path(__file__).resolve().parent / "fake_pages"


@lru_cache(maxsize=1)
def load_pages() -> tuple[FakePage, ...]:
    pages = []
    for path in sorted(PAGES_DIR.glob("*.md")):
        pages.append(_parse(path.name, path.read_text(encoding="utf-8")))
    return tuple(pages)


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class FakeSearchProvider:
    def __init__(self) -> None:
        self.search_calls = 0
        self.fetch_calls = 0

    async def search(self, query: str, *, limit: int) -> list[SearchHit]:
        self.search_calls += 1
        query_tokens = _tokens(query)
        scored: list[tuple[int, FakePage]] = []
        for page in load_pages():
            page_tokens = _tokens(" ".join(page.queries) + " " + page.title)
            overlap = len(query_tokens & page_tokens)
            if overlap > 0:
                scored.append((overlap, page))
        scored.sort(key=lambda item: (-item[0], item[1].url))
        return [
            SearchHit(url=page.url, title=page.title, published_at=page.published_at)
            for _, page in scored[:limit]
        ]

    async def fetch(self, url: str) -> FetchedPage:
        self.fetch_calls += 1
        for page in load_pages():
            if page.url == url:
                return FetchedPage(
                    url=page.url,
                    title=page.title,
                    markdown=page.body,
                    published_at=page.published_at,
                )
        raise LookupError(f"fake page not found: {url}")
