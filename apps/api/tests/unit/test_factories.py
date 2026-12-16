from __future__ import annotations

from app.core.config import Settings
from app.providers.embeddings.factory import get_embedding_provider
from app.providers.embeddings.fake import FakeEmbeddingProvider
from app.providers.llm.factory import get_llm
from app.providers.llm.fake import FakeLLM
from app.providers.search.factory import get_search_provider
from app.providers.search.fake import FakeSearchProvider
from app.providers.storage.factory import get_storage
from app.providers.storage.local import LocalStorage


def _settings(**overrides: object) -> Settings:
    values = {"database_url": "x", "redis_url": "y"}
    values.update(overrides)
    return Settings(_env_file=None, **values)  # type: ignore[arg-type]


def test_fake_factories() -> None:
    settings = _settings()
    assert isinstance(get_llm(settings), FakeLLM)
    assert isinstance(get_embedding_provider(settings), FakeEmbeddingProvider)
    assert isinstance(get_search_provider(settings), FakeSearchProvider)
    assert isinstance(get_storage(settings), LocalStorage)
