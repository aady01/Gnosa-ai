from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol


class BlockedDomainError(Exception):
    def __init__(self, host: str) -> None:
        super().__init__(f"blocked domain: {host}")
        self.host = host


@dataclass(frozen=True)
class SearchHit:
    url: str
    title: str
    published_at: date | None


@dataclass(frozen=True)
class FetchedPage:
    url: str
    title: str
    markdown: str
    published_at: date | None


class SearchProvider(Protocol):
    async def search(self, query: str, *, limit: int) -> list[SearchHit]: ...

    async def fetch(self, url: str) -> FetchedPage: ...


def _host(url: str) -> str:
    from urllib.parse import urlparse

    return (urlparse(url).hostname or "").lower()


def _is_blocked(host: str, blocked: tuple[str, ...]) -> bool:
    return any(host == b or host.endswith("." + b) for b in blocked)


class GuardedSearchProvider:
    def __init__(self, inner: SearchProvider, blocked_domains: tuple[str, ...]) -> None:
        self._inner = inner
        self._blocked = tuple(d.lower() for d in blocked_domains)

    async def search(self, query: str, *, limit: int) -> list[SearchHit]:
        hits = await self._inner.search(query, limit=limit)
        return [h for h in hits if not _is_blocked(_host(h.url), self._blocked)]

    async def fetch(self, url: str) -> FetchedPage:
        host = _host(url)
        if _is_blocked(host, self._blocked):
            raise BlockedDomainError(host)
        return await self._inner.fetch(url)
