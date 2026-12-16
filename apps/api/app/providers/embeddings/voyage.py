from __future__ import annotations

from typing import Any, Literal


class VoyageEmbeddingProvider:
    def __init__(self, api_key: str, model: str, dim: int) -> None:
        self._api_key = api_key
        self._model = model
        self._dim = dim

    @property
    def dim(self) -> int:
        return self._dim

    async def embed(
        self, texts: list[str], *, input_type: Literal["document", "query"]
    ) -> list[list[float]]:
        import voyageai  # lazy: optional extra

        client: Any = voyageai.AsyncClient(api_key=self._api_key)
        result = await client.embed(texts, model=self._model, input_type=input_type)
        vectors: list[list[float]] = [list(map(float, v)) for v in result.embeddings]
        for vec in vectors:
            if len(vec) != self._dim:
                raise ValueError(
                    f"EMBEDDING_DIM={self._dim} does not match model output dimension "
                    f"{len(vec)} for {self._model}"
                )
        return vectors
