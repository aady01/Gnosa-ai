from __future__ import annotations

import pytest

from app.providers.rate_limit import RateLimiter


class _Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


async def _sleeper(clock: _Clock, slept: list[float]):
    async def sleep(seconds: float) -> None:
        slept.append(seconds)
        clock.now += seconds

    return sleep


async def test_rate_limiter_without_limits_does_not_wait() -> None:
    limiter = RateLimiter()
    await limiter.acquire(10_000)
    await limiter.acquire(10_000)


async def test_rate_limiter_enforces_rpm() -> None:
    clock = _Clock()
    slept: list[float] = []
    limiter = RateLimiter(rpm=2, clock=clock, sleep=await _sleeper(clock, slept))

    await limiter.acquire()
    await limiter.acquire()
    assert slept == []

    await limiter.acquire()
    assert slept == [pytest.approx(60.0)]


async def test_rate_limiter_enforces_tpm() -> None:
    clock = _Clock()
    slept: list[float] = []
    limiter = RateLimiter(tpm=10, clock=clock, sleep=await _sleeper(clock, slept))

    await limiter.acquire(4)
    await limiter.acquire(4)
    assert slept == []

    await limiter.acquire(4)
    assert slept == [pytest.approx(60.0)]


async def test_rate_limiter_allows_oversized_single_request() -> None:
    clock = _Clock()
    slept: list[float] = []
    limiter = RateLimiter(tpm=5, clock=clock, sleep=await _sleeper(clock, slept))

    await limiter.acquire(10)
    assert slept == []

    await limiter.acquire(1)
    assert slept == [pytest.approx(60.0)]
