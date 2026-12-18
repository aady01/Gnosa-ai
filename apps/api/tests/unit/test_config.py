from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def _base(**overrides: object) -> Settings:
    values = {
        "database_url": "postgresql+asyncpg://u:p@localhost:5432/db",
        "redis_url": "redis://localhost:6379/0",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)  # type: ignore[arg-type]


def test_defaults_parse() -> None:
    s = _base()
    assert s.embedding_dim == 1024
    assert s.embedding_batch_size == 64
    assert s.voyage_rpm is None
    assert s.voyage_tpm is None
    assert s.gemini_rpm is None
    assert s.gemini_max_retries == 3
    assert s.llm_provider == "fake"
    assert s.cors_origin_list == ["http://localhost:3000"]
    assert s.recency_months == 12


def test_missing_required_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("REDIS_URL", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)  # type: ignore[call-arg]


def test_provider_validation_anthropic_requires_keys() -> None:
    with pytest.raises(ValidationError):
        _base(llm_provider="anthropic")


def test_provider_validation_voyage_requires_keys() -> None:
    with pytest.raises(ValidationError):
        _base(embedding_provider="voyage")


def test_blocked_domains_parsed() -> None:
    s = _base(blocked_domains="a.com, b.com")
    assert s.blocked_domain_list == ["a.com", "b.com"]
