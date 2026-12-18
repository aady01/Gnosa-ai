from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Literal

logger = logging.getLogger(__name__)

# The free tier allows 3 RPM. Start conservatively after the first 429 and
# retry once; never sleep for hours if the API sends a huge Retry-After.
DEFAULT_RATE_LIMIT_BACKOFF_SECONDS = 21.0
MAX_RATE_LIMIT_BACKOFF_SECONDS = 60.0
MAX_CACHE_ITEMS = 512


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
    def __init__(self, api_key: str, model: str, dim: int) -> None:
        self._api_key = api_key
        self._model = model
        self._dim = dim
        self._cache: dict[tuple[str, str, str], list[float]] = {}
        self._throttle = asyncio.Lock()
        self._min_interval = 0.0
        self._last_request_started: float | None = None

    @property
    def dim(self) -> int:
        return self._dim

    @staticmethod
    def _load_sdk() -> tuple[Any, type[BaseException]]:
        # Lazy: voyageai lives in the optional `providers` extra.
        from voyageai.client_async import AsyncClient
        from voyageai.error import RateLimitError

        return AsyncClient, RateLimitError

    def _seconds_until_next_request(self) -> float:
        if self._last_request_started is None or self._min_interval <= 0.0:
            return 0.0
        elapsed = time.monotonic() - self._last_request_started
        return max(0.0, self._min_interval - elapsed)

    async def _embed_missing(
        self, client: Any, texts: list[str], input_type: str
    ) -> list[list[float]]:
        _, rate_limit_error = self._load_sdk()
        async with self._throttle:
            for attempt in range(2):
                wait = self._seconds_until_next_request()
                if wait > 0.0:
                    await asyncio.sleep(wait)
                self._last_request_started = time.monotonic()
                try:
                    result = await client.embed(texts, model=self._model, input_type=input_type)
                    break
                except rate_limit_error as exc:
                    if attempt == 1:
                        raise RuntimeError(
                            "Voyage API rate limit persisted after one retry"
                        ) from exc
                    backoff = _rate_limit_backoff(exc)
                    self._min_interval = max(self._min_interval, backoff)
                    logger.warning(
                        "Voyage rate limited; retrying once and pacing requests at %.2fs",
                        self._min_interval,
                    )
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
