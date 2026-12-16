from __future__ import annotations

from datetime import UTC, datetime

import app.core.clock as clock


def test_now_is_utc_aware() -> None:
    value = clock.now()
    assert value.tzinfo is not None
    assert value.utcoffset() == UTC.utcoffset(None)


def test_now_can_be_frozen(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    fixed = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)

    class FakeDateTime(datetime):
        @classmethod
        def now(cls, tz=None):  # type: ignore[no-untyped-def]
            return fixed

    monkeypatch.setattr(clock, "datetime", FakeDateTime)
    assert clock.now() == fixed
