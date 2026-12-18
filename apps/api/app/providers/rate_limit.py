from __future__ import annotations

import asyncio
import time
from collections import deque
from collections.abc import Awaitable, Callable

WINDOW_SECONDS = 60.0


class RateLimiter:
    """Sliding-window client-side requests-per-minute and tokens-per-minute limiter."""

    def __init__(
        self,
        *,
        rpm: int | None = None,
        tpm: int | None = None,
        clock: Callable[[], float] | None = None,
        sleep: Callable[[float], Awaitable[None]] | None = None,
    ) -> None:
        if rpm is not None and rpm <= 0:
            raise ValueError("rpm must be positive")
        if tpm is not None and tpm <= 0:
            raise ValueError("tpm must be positive")
        self._rpm = rpm
        self._tpm = tpm
        self._clock = clock
        self._sleep = sleep
        self._events: deque[tuple[float, int]] = deque()
        self._total_tokens = 0
        self._lock = asyncio.Lock()

    async def acquire(self, tokens: int = 0) -> None:
        if self._rpm is None and self._tpm is None:
            return
        tokens = max(0, tokens)
        async with self._lock:
            while True:
                now = self._now()
                cutoff = now - WINDOW_SECONDS
                while self._events and self._events[0][0] <= cutoff:
                    _, expired_tokens = self._events.popleft()
                    self._total_tokens -= expired_tokens

                over_rpm = self._rpm is not None and len(self._events) >= self._rpm
                over_tpm = self._tpm is not None and self._total_tokens + tokens > self._tpm
                if not over_rpm and not over_tpm:
                    break

                wait_until = now
                if over_rpm and self._events:
                    wait_until = max(wait_until, self._events[0][0] + WINDOW_SECONDS)
                if over_tpm and self._events:
                    overflowing = self._total_tokens + tokens - (self._tpm or 0)
                    removed_tokens = 0
                    for timestamp, event_tokens in self._events:
                        removed_tokens += event_tokens
                        wait_until = max(wait_until, timestamp + WINDOW_SECONDS)
                        if removed_tokens >= overflowing:
                            break

                delay = wait_until - now
                if delay > 0.0:
                    await self._sleep_for(delay)
                else:
                    # A single request can exceed the configured TPM on its own.
                    break

            self._events.append((self._now(), tokens))
            self._total_tokens += tokens

    def _now(self) -> float:
        return time.monotonic() if self._clock is None else self._clock()

    async def _sleep_for(self, delay: float) -> None:
        if self._sleep is None:
            await asyncio.sleep(delay)
        else:
            await self._sleep(delay)
