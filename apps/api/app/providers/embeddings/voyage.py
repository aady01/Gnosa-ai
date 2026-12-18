from __future__ import annotations

import asyncio
import logging
import math
from typing import Any, Literal

from app.providers.rate_limit import RateLimiter

logger = logging.getLogger(__name__)

# Conservative token estimate: English averages closer to 4 chars/token, and
# undercounting would exceed a configured TPM limit.
ESTIMATE_CHARS_PER_TOKEN = 3
DEFAULT_RATE_LIMIT_BACKOFF_SECONDS = 2.0
MAX_RATE_LIMIT_BACKOFF_SECONDS = 60.0
MAX_CACHE_ITEMS = 512


def _estimate_tokens(texts: list[str]) -> int:
    return sum(max(1, math.ceil(len(text) / ESTIMATE_CHARS_PER_TOKEN)) for text in texts)


def _rate_limit_backoff(exc: BaseException) -> float:
    headers = getattr(exc, "headers", None)
    if headers:
        for name in ("retry-after", "Retry-After"):
            value = headers.get(name)
            if value is None:
                continue
            try:
                seconds = float(value)
            except (TypeError, ValueError):
                continue
            return min(max(seconds, 0.0), MAX_RATE_LIMIT_BACKOFF_SECONDS)
    return DEFAULT_RATE_LIMIT_BACKOFF_SECONDS


class VoyageEmbeddingProvider:
    def __init__(
        self,
        api_key: str,
        model: str,
        dim: int,
        *,
        rpm: int | None = None,
        tpm: int | None = None,
        limiter: RateLimiter | None = None,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._dim = dim
        self._cache: dict[tuple[str, str, str], list[float]] = {}
        self._limiter = limiter or RateLimiter(rpm=rpm, tpm=tpm)

    @property
    def dim(self) -> int:
        return self._dim

    @staticmethod
    def _load_sdk() -> tuple[Any, type[BaseException]]:
        # Lazy: voyageai lives in the optional `providers` extra.
        from voyageai.client_async import AsyncClient
        from voyageai.error import RateLimitError

        return AsyncClient, RateLimitError

    async def _embed_missing(
        self, client: Any, texts: list[str], input_type: str
    ) -> list[list[float]]:
        _, rate_limit_error = self._load_sdk()
        tokens = _estimate_tokens(texts)
        for attempt in range(2):
            await self._limiter.acquire(tokens)
            try:
                result = await client.embed(texts, model=self._model, input_type=input_type)
                break
            except rate_limit_error as exc:
                if attempt == 1:
                    raise RuntimeError("Voyage API rate limit persisted after one retry") from exc
                backoff = _rate_limit_backoff(exc)
                logger.warning(
                    "Voyage rate limited; retrying once in %.2fs (set VOYAGE_RPM/VOYAGE_TPM "
                    "for client-side pacing)",
                    backoff,
                )
                await asyncio.sleep(backoff)
        vectors: list[list[float]] = [list(map(float, v)) for v in result.embeddings]
        if len(vectors) != len(texts):
            raise ValueError(f"Voyage returned {len(vectors)} embeddings for {len(texts)} inputs")
        for vec in vectors:
            if len(vec) != self._dim:
                raise ValueError(
                    f"EMBEDDING_DIM={self._dim} does not match model output dimension "
                    f"{len(vec)} for {self._model}"
                )
        return vectors

    async def embed(
        self, texts: list[str], *, input_type: Literal["document", "query"]
    ) -> list[list[float]]:
        keys = [(self._model, input_type, text) for text in texts]
        missing: list[str] = []
        seen: set[str] = set()
        for _, _, text in keys:
            if (self._model, input_type, text) not in self._cache and text not in seen:
                missing.append(text)
                seen.add(text)

        if missing:
            AsyncClient, _ = self._load_sdk()
            client: Any = AsyncClient(api_key=self._api_key)
            vectors = await self._embed_missing(client, missing, input_type)
            if len(self._cache) + len(missing) > MAX_CACHE_ITEMS:
                self._cache.clear()
            for text, vector in zip(missing, vectors, strict=True):
                self._cache[(self._model, input_type, text)] = vector

        return [list(self._cache[key]) for key in keys]
