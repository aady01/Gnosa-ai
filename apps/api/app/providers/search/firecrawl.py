from __future__ import annotations

import asyncio
from datetime import date
from typing import Any

from app.providers.search.base import FetchedPage, SearchHit


def _meta_value(meta: Any, *keys: str) -> Any:
    if not meta:
        return None
    for key in keys:
        value = meta.get(key) if isinstance(meta, dict) else getattr(meta, key, None)
        if value:
            return value
    return None


def _as_date(value: Any) -> date | None:
    if isinstance(value, date):
        return value
    if isinstance(value, str) and len(value) >= 10:
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


class FirecrawlSearchProvider:
    """Firecrawl-backed search. Written against the current SDK; not exercised in CI."""

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    def _client(self) -> Any:
        from firecrawl import Firecrawl

        return Firecrawl(api_key=self._api_key)

    async def search(self, query: str, *, limit: int) -> list[SearchHit]:
        def run() -> Any:
            return self._client().search(query, limit=limit)

        data = await asyncio.to_thread(run)
        items = getattr(data, "data", None) or getattr(data, "web", None) or data or []
        hits: list[SearchHit] = []
        for item in items:
            meta = getattr(item, "metadata", None) or {}
            url = getattr(item, "url", None) or _meta_value(meta, "sourceURL", "source_url", "url")
            if not url:
                continue
            title = getattr(item, "title", None) or _meta_value(meta, "title") or url
            published = getattr(item, "published_at", None) or _meta_value(
                meta, "publishedTime", "published_time"
            )
            hits.append(
                SearchHit(
                    url=str(url),
                    title=str(title),
                    published_at=_as_date(published),
                )
            )
        return hits[:limit]

    async def fetch(self, url: str) -> FetchedPage:
        def run() -> Any:
            return self._client().scrape(url, formats=["markdown"])

        data = await asyncio.to_thread(run)
        meta = getattr(data, "metadata", None) or {}
        markdown = getattr(data, "markdown", None) or ""
        title = _meta_value(meta, "title") or url
        return FetchedPage(
            url=url,
            title=str(title),
            markdown=str(markdown),
            published_at=_as_date(_meta_value(meta, "publishedTime", "published_time")),
        )
