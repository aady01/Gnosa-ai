from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from app.core.config import Settings


class Reranker(Protocol):
    async def rerank[T](self, query: str, items: Sequence[T], top_k: int) -> list[T]: ...


class NoopReranker:
    async def rerank[T](self, query: str, items: Sequence[T], top_k: int) -> list[T]:
        return list(items[:top_k])


def get_reranker(settings: Settings) -> Reranker:
    if settings.reranker == "none":
        return NoopReranker()
    raise NotImplementedError("PHASE-later: reranker")
