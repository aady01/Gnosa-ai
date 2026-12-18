from __future__ import annotations

from app.core.config import Settings
from app.providers.embeddings.base import EmbeddingProvider
from app.providers.embeddings.fake import FakeEmbeddingProvider
from app.providers.embeddings.voyage import VoyageEmbeddingProvider


def get_embedding_provider(settings: Settings) -> EmbeddingProvider:
    if settings.embedding_provider == "voyage":
        return VoyageEmbeddingProvider(
            api_key=settings.voyage_api_key,
            model=settings.embedding_model,
            dim=settings.embedding_dim,
            rpm=settings.voyage_rpm,
            tpm=settings.voyage_tpm,
        )
    return FakeEmbeddingProvider(dim=settings.embedding_dim)
