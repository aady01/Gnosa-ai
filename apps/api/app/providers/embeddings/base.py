from __future__ import annotations

from typing import Literal, Protocol


class EmbeddingProvider(Protocol):
    async def embed(
        self, texts: list[str], *, input_type: Literal["document", "query"]
    ) -> list[list[float]]: ...

    @property
    def dim(self) -> int: ...
