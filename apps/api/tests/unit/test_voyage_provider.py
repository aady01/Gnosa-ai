from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.providers.embeddings import voyage as voyage_module
from app.providers.embeddings.voyage import VoyageEmbeddingProvider


class _RateLimitError(Exception):
    def __init__(self, headers: dict[str, str] | None = None) -> None:
        super().__init__("rate limited")
        self.headers = headers or {}


class _FakeVoyageClient:
    calls: list[tuple[list[str], str]] = []
    failures: list[BaseException] = []
    dim = 4

    def __init__(self, *, api_key: str) -> None:
        self.api_key = api_key

    async def embed(self, texts: list[str], *, model: str, input_type: str) -> SimpleNamespace:
        type(self).calls.append((list(texts), input_type))
        if type(self).failures:
            raise type(self).failures.pop(0)
        return SimpleNamespace(embeddings=[[float(len(text)), 0.0, 0.0, 1.0] for text in texts])


@pytest.fixture(autouse=True)
def _fake_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    _FakeVoyageClient.calls = []
    _FakeVoyageClient.failures = []
    monkeypatch.setattr(
        VoyageEmbeddingProvider,
        "_load_sdk",
        staticmethod(lambda: (_FakeVoyageClient, _RateLimitError)),
    )


async def test_voyage_caches_per_text_and_deduplicates_batch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = VoyageEmbeddingProvider(api_key="k", model="voyage-4", dim=4)

    first = await provider.embed(["alpha", "beta", "alpha"], input_type="query")
    second = await provider.embed(["beta"], input_type="query")
    other_type = await provider.embed(["beta"], input_type="document")

    assert len(first) == 3
    assert second == [first[1]]
    assert other_type[0][0] == 4.0
    assert _FakeVoyageClient.calls == [
        (["alpha", "beta"], "query"),
        (["beta"], "document"),
    ]


async def test_voyage_adapts_pacing_and_retries_once_after_rate_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(voyage_module.asyncio, "sleep", fake_sleep)
    _FakeVoyageClient.failures = [_RateLimitError()]
    provider = VoyageEmbeddingProvider(api_key="k", model="voyage-4", dim=4)

    vectors = await provider.embed(["alpha"], input_type="query")

    assert len(vectors) == 1
    assert _FakeVoyageClient.calls == [(["alpha"], "query"), (["alpha"], "query")]
    assert len(slept) == 1
    assert slept[0] == pytest.approx(voyage_module.DEFAULT_RATE_LIMIT_BACKOFF_SECONDS, abs=0.1)
    assert provider._min_interval == voyage_module.DEFAULT_RATE_LIMIT_BACKOFF_SECONDS

    await provider.embed(["new"], input_type="query")
    assert len(slept) == 2
    assert slept[1] > 0.0


async def test_voyage_rate_limit_retry_is_bounded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_sleep(seconds: float) -> None:
        return None

    monkeypatch.setattr(voyage_module.asyncio, "sleep", fake_sleep)
    _FakeVoyageClient.failures = [
        _RateLimitError({"retry-after": "3600"}),
        _RateLimitError({"retry-after": "3600"}),
    ]
    provider = VoyageEmbeddingProvider(api_key="k", model="voyage-4", dim=4)

    with pytest.raises(RuntimeError, match="persisted after one retry"):
        await provider.embed(["alpha"], input_type="query")

    assert len(_FakeVoyageClient.calls) == 2
    assert provider._min_interval == voyage_module.MAX_RATE_LIMIT_BACKOFF_SECONDS


async def test_voyage_rejects_dimension_mismatch() -> None:
    provider = VoyageEmbeddingProvider(api_key="k", model="voyage-4", dim=5)
    with pytest.raises(ValueError, match="EMBEDDING_DIM=5"):
        await provider.embed(["alpha"], input_type="query")
