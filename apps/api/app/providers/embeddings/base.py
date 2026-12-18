from __future__ import annotations

from typing import Literal, Protocol


class EmbeddingProvider(Protocol):
    async def embed(
        self, texts: list[str], *, input_type: Literal["document", "query"]
    ) -> list[list[float]]: ...

    @property
    def dim(self) -> int: ...


async def embed_in_batches(
    embedder: EmbeddingProvider,
    texts: list[str],
    *,
    batch_size: int,
    input_type: Literal["document", "query"],
) -> list[list[float]]:
    if batch_size <= 0:
        raise ValueError("embedding batch size must be positive")
    vectors: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        vectors.extend(await embedder.embed(batch, input_type=input_type))
    return vectors
