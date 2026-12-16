from __future__ import annotations

import re

_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PROFILE = re.compile(
    r"\b(?:https?://)?(?:www\.)?(?:linkedin\.com/(?:in|pub)|github\.com)/[^\s,;]+",
    re.IGNORECASE,
)
_URL = re.compile(r"\b(?:https?://|www\.)[^\s,;]+", re.IGNORECASE)
_PHONE = re.compile(r"\+?\d[\d\s().-]{7,}\d")


def redact(text: str) -> str:
    """Replace email, profile URLs, URLs and phone numbers with placeholders."""
    text = _EMAIL.sub("[EMAIL]", text)
    text = _PROFILE.sub("[PROFILE]", text)
    text = _URL.sub("[URL]", text)
    text = _PHONE.sub("[PHONE]", text)
    return text
