from __future__ import annotations

from app.services import pii


def test_redacts_email() -> None:
    assert pii.redact("mail jordan.rivera@example.com now") == "mail [EMAIL] now"


def test_redacts_phone() -> None:
    out = pii.redact("call +1 555-0100 today")
    assert "[PHONE]" in out
    assert "555" not in out


def test_redacts_url() -> None:
    assert "[URL]" in pii.redact("see https://example.com/path for details")


def test_redacts_profile() -> None:
    out = pii.redact("profile github.com/jordanrivera is public")
    assert "[PROFILE]" in out
    assert "github.com" not in out
