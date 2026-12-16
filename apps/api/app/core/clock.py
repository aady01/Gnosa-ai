from __future__ import annotations

from datetime import UTC, datetime


def now() -> datetime:
    """Current timezone-aware UTC time. Tests freeze it by monkeypatching."""
    return datetime.now(UTC)
