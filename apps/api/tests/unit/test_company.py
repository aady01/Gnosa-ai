from __future__ import annotations

import pytest

from app.services.company import normalize


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Acme Robotics", "acme robotics"),
        ("Acme Robotics, Inc.", "acme robotics"),
        ("ACME ROBOTICS LLC", "acme robotics"),
        ("Amazon.com, Inc.", "amazon"),
        ("Facebook", "meta"),
        ("Meta Platforms", "meta"),
    ],
)
def test_normalize(raw: str, expected: str) -> None:
    assert normalize(raw) == expected
