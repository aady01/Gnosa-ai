from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import Field, ValidationError

from app.core.config import Settings
from app.providers.llm import gemini_llm
from app.providers.llm.factory import get_llm
from app.providers.llm.gemini_llm import (
    GEMINI_SUPPORTED_SCHEMA_KEYWORDS,
    GeminiLLM,
    gemini_json_schema,
)
from app.providers.rate_limit import RateLimiter
from app.schemas.common import Strict, inline_json_schema
from app.schemas.jd import JDParsed
from app.schemas.research import ExtractedRecords
from app.schemas.resume import GapAnalysis, ResumeParsed
from app.schemas.revision_map import MapDraft

VALID_ANSWER = '{"greeting": "hi", "provider_ok": true}'


class Answer(Strict):
    greeting: str
    provider_ok: bool


class _FakeAPIError(Exception):
    def __init__(self, code: int, *, message: str = "boom", details: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = "ERROR"
        self.details = details


class _FakeConfig:
    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs


class _FakeSDK:
    def __init__(self, responses: list[Any]) -> None:
        self.responses = list(responses)
        self.calls: list[SimpleNamespace] = []
        self.api_keys: list[str] = []
        sdk = self

        class _Models:
            async def generate_content(
                self, *, model: str, contents: str, config: _FakeConfig
            ) -> Any:
                sdk.calls.append(SimpleNamespace(model=model, contents=contents, config=config))
                item = sdk.responses.pop(0)
                if isinstance(item, BaseException):
                    raise item
                return item

        class _Client:
            def __init__(self, *, api_key: str) -> None:
                sdk.api_keys.append(api_key)
                self.aio = SimpleNamespace(models=_Models())

        class _Types:
            GenerateContentConfig = _FakeConfig

        self.Client = _Client
        self.types = _Types()


def _make_llm(monkeypatch: pytest.MonkeyPatch, responses: list[Any]) -> tuple[GeminiLLM, _FakeSDK]:
    sdk = _FakeSDK(responses)
    llm = GeminiLLM(
        api_key="test-key", model_extraction="gemini-fast", model_synthesis="gemini-pro"
    )
    monkeypatch.setattr(GeminiLLM, "_load_sdk", staticmethod(lambda: (sdk, sdk.types)))
    return llm, sdk


def _response(text: str, *, prompt_tokens: int = 11, candidate_tokens: int = 7) -> Any:
    return SimpleNamespace(
        text=text,
        usage_metadata=SimpleNamespace(
            prompt_token_count=prompt_tokens, candidates_token_count=candidate_tokens
        ),
    )


def _collect_schema_keywords(node: Any, found: set[str]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            found.add(key)
            if key == "properties" and isinstance(value, dict):
                for sub in value.values():
                    _collect_schema_keywords(sub, found)
            else:
                _collect_schema_keywords(value, found)
    elif isinstance(node, list):
        for item in node:
            _collect_schema_keywords(item, found)


def test_gemini_factory_and_missing_key() -> None:
    settings = Settings(
        _env_file=None,
        database_url="x",
        redis_url="y",
        llm_provider="gemini",
        gemini_api_key="key",
        llm_model_extraction="gemini-fast",
        llm_model_synthesis="gemini-pro",
    )  # type: ignore[arg-type]
    assert isinstance(get_llm(settings), GeminiLLM)
    with pytest.raises(ValidationError, match="GEMINI_API_KEY"):
        Settings(
            _env_file=None,
            database_url="x",
            redis_url="y",
            llm_provider="gemini",
            llm_model_extraction="gemini-fast",
            llm_model_synthesis="gemini-pro",
        )  # type: ignore[arg-type]


async def test_gemini_happy_path(monkeypatch: pytest.MonkeyPatch) -> None:
    llm, sdk = _make_llm(monkeypatch, [_response(VALID_ANSWER)])
    result = await llm.complete_structured(
        role="extraction", system="sys", user="usr", schema=Answer
    )
    assert result.parsed == Answer(greeting="hi", provider_ok=True)
    assert result.model == "gemini-fast"
    assert (result.input_tokens, result.output_tokens) == (11, 7)
    assert result.latency_ms >= 0.0
    assert sdk.api_keys == ["test-key"]
    call = sdk.calls[0]
    assert call.model == "gemini-fast"
    assert call.contents == "usr"
    config = call.config.kwargs
    assert config["system_instruction"] == "sys"
    assert config["response_mime_type"] == "application/json"
    assert config["max_output_tokens"] == 16384
    assert config["response_json_schema"] == gemini_json_schema(Answer)


async def test_gemini_role_selects_synthesis_model(monkeypatch: pytest.MonkeyPatch) -> None:
    llm, sdk = _make_llm(monkeypatch, [_response(VALID_ANSWER)])
    result = await llm.complete_structured(
        role="synthesis", system="sys", user="usr", schema=Answer
    )
    assert result.model == "gemini-pro"
    assert sdk.calls[0].model == "gemini-pro"


async def test_gemini_validation_error_retries_once_with_error_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    llm, sdk = _make_llm(monkeypatch, [_response('{"greeting": 42}'), _response(VALID_ANSWER)])
    result = await llm.complete_structured(
        role="extraction", system="sys", user="usr", schema=Answer
    )
    assert result.parsed.provider_ok is True
    assert len(sdk.calls) == 2
    assert sdk.calls[0].contents == "usr"
    assert sdk.calls[1].contents.startswith("usr\n\nYour previous output failed validation:\n")


async def test_gemini_validation_gives_up_after_one_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    llm, sdk = _make_llm(
        monkeypatch, [_response('{"greeting": 42}'), _response('{"greeting": 43}')]
    )
    with pytest.raises(ValidationError):
        await llm.complete_structured(role="extraction", system="sys", user="usr", schema=Answer)
    assert len(sdk.calls) == 2


async def test_gemini_empty_response_error_reports_safe_diagnostics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    response = SimpleNamespace(
        text=None,
        candidates=[
            SimpleNamespace(
                finish_reason="MAX_TOKENS",
                content=SimpleNamespace(parts=[SimpleNamespace(thought=True, text=None)]),
            )
        ],
        prompt_feedback=SimpleNamespace(block_reason=None),
        usage_metadata=SimpleNamespace(
            prompt_token_count=1200,
            candidates_token_count=0,
            thoughts_token_count=4096,
            total_token_count=5296,
        ),
    )
    llm, sdk = _make_llm(monkeypatch, [response])
    with pytest.raises(ValueError, match="MAX_TOKENS") as exc_info:
        await llm.complete_structured(role="synthesis", system="sys", user="usr", schema=Answer)
    message = str(exc_info.value)
    assert "thought_parts=1" in message
    assert "thought_tokens=4096" in message
    assert "total_tokens=5296" in message
    assert len(sdk.calls) == 1


async def test_gemini_retries_once_on_429_honouring_reported_delay(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(gemini_llm.asyncio, "sleep", fake_sleep)
    details = {
        "error": {
            "details": [
                {
                    "@type": "type.googleapis.com/google.rpc.RetryInfo",
                    "retryDelay": "1.5s",
                }
            ]
        }
    }
    llm, sdk = _make_llm(
        monkeypatch, [_FakeAPIError(429, details=details), _response(VALID_ANSWER)]
    )
    result = await llm.complete_structured(
        role="extraction", system="sys", user="usr", schema=Answer
    )
    assert result.parsed.provider_ok is True
    assert slept == [1.5]
    assert len(sdk.calls) == 2


async def test_gemini_caps_huge_reported_retry_delay(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(gemini_llm.asyncio, "sleep", fake_sleep)
    details = {
        "error": {
            "details": [
                {
                    "@type": "type.googleapis.com/google.rpc.RetryInfo",
                    "retryDelay": "41118s",
                }
            ]
        }
    }
    llm, sdk = _make_llm(
        monkeypatch, [_FakeAPIError(429, details=details), _response(VALID_ANSWER)]
    )
    result = await llm.complete_structured(
        role="extraction", system="sys", user="usr", schema=Answer
    )
    assert result.parsed.provider_ok is True
    assert slept == [gemini_llm.MAX_RETRY_DELAY_SECONDS]
    assert len(sdk.calls) == 2


async def test_gemini_retries_503_with_exponential_backoff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(gemini_llm.asyncio, "sleep", fake_sleep)
    llm, sdk = _make_llm(
        monkeypatch,
        [_FakeAPIError(503), _FakeAPIError(503), _response(VALID_ANSWER)],
    )
    result = await llm.complete_structured(
        role="extraction", system="sys", user="usr", schema=Answer
    )
    assert result.parsed.provider_ok is True
    assert slept == [2.0, 4.0]
    assert len(sdk.calls) == 3


async def test_gemini_transient_error_gives_up_after_max_retries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(gemini_llm.asyncio, "sleep", fake_sleep)
    llm, sdk = _make_llm(monkeypatch, [_FakeAPIError(503) for _ in range(4)])
    with pytest.raises(RuntimeError, match=r"after 3 retries \(status 503\)"):
        await llm.complete_structured(role="extraction", system="sys", user="usr", schema=Answer)
    assert slept == [2.0, 4.0, 8.0]
    assert len(sdk.calls) == 4


async def test_gemini_retry_attempts_are_configurable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(gemini_llm.asyncio, "sleep", fake_sleep)
    sdk = _FakeSDK([_FakeAPIError(503), _FakeAPIError(503)])
    llm = GeminiLLM(
        api_key="k",
        model_extraction="gemini-fast",
        model_synthesis="gemini-pro",
        max_retries=1,
    )
    monkeypatch.setattr(GeminiLLM, "_load_sdk", staticmethod(lambda: (sdk, sdk.types)))
    with pytest.raises(RuntimeError, match=r"after 1 retries \(status 503\)"):
        await llm.complete_structured(role="extraction", system="sys", user="usr", schema=Answer)
    assert slept == [2.0]
    assert len(sdk.calls) == 2


async def test_gemini_uses_configured_rpm_limiter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Clock:
        now = 0.0

    clock = Clock()
    slept: list[float] = []

    async def fake_limiter_sleep(seconds: float) -> None:
        slept.append(seconds)
        clock.now += seconds

    sdk = _FakeSDK([_response(VALID_ANSWER), _response(VALID_ANSWER)])
    limiter = RateLimiter(rpm=1, clock=lambda: clock.now, sleep=fake_limiter_sleep)
    llm = GeminiLLM(
        api_key="k",
        model_extraction="gemini-fast",
        model_synthesis="gemini-pro",
        limiter=limiter,
    )
    monkeypatch.setattr(GeminiLLM, "_load_sdk", staticmethod(lambda: (sdk, sdk.types)))

    await llm.complete_structured(role="extraction", system="sys", user="usr", schema=Answer)
    await llm.complete_structured(role="extraction", system="sys", user="usr", schema=Answer)

    assert slept == [pytest.approx(60.0)]
    assert len(sdk.calls) == 2


async def test_gemini_non_transient_error_is_not_retried(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    error = _FakeAPIError(400)
    llm, sdk = _make_llm(monkeypatch, [error])
    with pytest.raises(_FakeAPIError) as excinfo:
        await llm.complete_structured(role="extraction", system="sys", user="usr", schema=Answer)
    assert excinfo.value is error
    assert len(sdk.calls) == 1


async def test_gemini_missing_usage_is_zero_and_warned(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    warnings: list[str] = []

    def capture_warning(message: object, *args: object, **kwargs: object) -> None:
        warnings.append(message % args if args else str(message))

    monkeypatch.setattr(gemini_llm.logger, "warning", capture_warning)
    llm, _ = _make_llm(monkeypatch, [SimpleNamespace(text=VALID_ANSWER, usage_metadata=None)])
    result = await llm.complete_structured(
        role="extraction", system="sys", user="usr", schema=Answer
    )
    assert (result.input_tokens, result.output_tokens) == (0, 0)
    assert any("usage_metadata" in message for message in warnings)


def test_gemini_strips_unsupported_schema_keywords() -> None:
    class Annotated(Strict):
        name: str = Field(min_length=2, max_length=10, default="ab")
        tags: list[str] = Field(default_factory=list, min_length=1, max_length=3)

    raw_keys: set[str] = set()
    _collect_schema_keywords(inline_json_schema(Annotated), raw_keys)
    assert {"default", "minLength", "maxLength"} <= raw_keys

    clean = gemini_json_schema(Annotated)
    clean_keys: set[str] = set()
    _collect_schema_keywords(clean, clean_keys)
    assert clean_keys <= GEMINI_SUPPORTED_SCHEMA_KEYWORDS
    assert {"default", "minLength", "maxLength"}.isdisjoint(clean_keys)
    assert {"minItems", "maxItems"} <= clean_keys
    assert clean["properties"]["name"]["type"] == "string"


def test_gemini_schemas_for_pipeline_models_only_use_supported_keywords() -> None:
    raw_unsupported: set[str] = set()
    for model in (ResumeParsed, JDParsed, GapAnalysis, ExtractedRecords, MapDraft):
        raw_keys: set[str] = set()
        _collect_schema_keywords(inline_json_schema(model), raw_keys)
        raw_unsupported |= raw_keys - GEMINI_SUPPORTED_SCHEMA_KEYWORDS
        clean_keys: set[str] = set()
        _collect_schema_keywords(gemini_json_schema(model), clean_keys)
        assert clean_keys <= GEMINI_SUPPORTED_SCHEMA_KEYWORDS, model.__name__
    assert raw_unsupported
