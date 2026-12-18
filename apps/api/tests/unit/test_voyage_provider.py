from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.providers.embeddings import voyage as voyage_module
from app.providers.embeddings.voyage import VoyageEmbeddingProvider, _estimate_tokens
from app.providers.rate_limit import RateLimiter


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


class _Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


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
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(voyage_module.asyncio, "sleep", fake_sleep)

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
    assert slept == []


async def test_voyage_uses_configured_rpm_limiter() -> None:
    clock = _Clock()
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)
        clock.now += seconds

    limiter = RateLimiter(rpm=1, clock=clock, sleep=fake_sleep)
    provider = VoyageEmbeddingProvider(api_key="k", model="voyage-4", dim=4, limiter=limiter)

    await provider.embed(["alpha"], input_type="query")
    await provider.embed(["beta"], input_type="query")

    assert slept == [pytest.approx(60.0)]
    assert _FakeVoyageClient.calls == [(["alpha"], "query"), (["beta"], "query")]


async def test_voyage_retries_once_after_rate_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(voyage_module.asyncio, "sleep", fake_sleep)
    _FakeVoyageClient.failures = [_RateLimitError({"retry-after": "1.5"})]
    provider = VoyageEmbeddingProvider(api_key="k", model="voyage-4", dim=4)

    vectors = await provider.embed(["alpha"], input_type="query")

    assert len(vectors) == 1
    assert _FakeVoyageClient.calls == [(["alpha"], "query"), (["alpha"], "query")]
    assert slept == [1.5]


async def test_voyage_rate_limit_retry_is_bounded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(voyage_module.asyncio, "sleep", fake_sleep)
    _FakeVoyageClient.failures = [
        _RateLimitError({"retry-after": "3600"}),
        _RateLimitError({"retry-after": "3600"}),
    ]
    provider = VoyageEmbeddingProvider(api_key="k", model="voyage-4", dim=4)

    with pytest.raises(RuntimeError, match="persisted after one retry"):
        await provider.embed(["alpha"], input_type="query")

    assert len(_FakeVoyageClient.calls) == 2
    assert slept == [voyage_module.MAX_RATE_LIMIT_BACKOFF_SECONDS]


def test_voyage_token_estimate_is_conservative() -> None:
    assert _estimate_tokens(["alpha"]) == 2
    assert _estimate_tokens(["a", "abcdef"]) == 3
    assert _estimate_tokens([""]) == 1


async def test_voyage_rejects_dimension_mismatch() -> None:
    provider = VoyageEmbeddingProvider(api_key="k", model="voyage-4", dim=5)
    with pytest.raises(ValueError, match="EMBEDDING_DIM=5"):
        await provider.embed(["alpha"], input_type="query")
