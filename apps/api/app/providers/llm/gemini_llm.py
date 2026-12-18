from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.providers.llm.base import LLMResult, Role
from app.providers.rate_limit import RateLimiter
from app.schemas.common import inline_json_schema

T = TypeVar("T", bound=BaseModel)

logger = logging.getLogger(__name__)

# RetryInfo can report hours for exhausted daily quotas. Cap each wait instead
# of stalling a request for that entire window.
MAX_RETRY_DELAY_SECONDS = 60.0
GEMINI_INITIAL_BACKOFF_SECONDS = 2.0

# Keywords accepted by the Gemini API's response_json_schema (see the
# `google.genai.types.GenerateContentConfig.response_json_schema` docs).
# Pydantic emits unsupported annotations such as `default`, `minLength` and
# `maxLength`; those are stripped before the schema is sent, and strict
# Pydantic validation still runs on the returned JSON.
GEMINI_SUPPORTED_SCHEMA_KEYWORDS = frozenset(
    {
        "$id",
        "$defs",
        "$ref",
        "$anchor",
        "type",
        "format",
        "title",
        "description",
        "enum",
        "items",
        "prefixItems",
        "minItems",
        "maxItems",
        "minimum",
        "maximum",
        "anyOf",
        "oneOf",
        "properties",
        "additionalProperties",
        "required",
        "propertyOrdering",
    }
)


def _sanitize_schema(node: Any) -> Any:
    if isinstance(node, dict):
        result: dict[str, Any] = {}
        for key, value in node.items():
            if key not in GEMINI_SUPPORTED_SCHEMA_KEYWORDS:
                continue
            if key == "properties" and isinstance(value, dict):
                result[key] = {name: _sanitize_schema(sub) for name, sub in value.items()}
            else:
                result[key] = _sanitize_schema(value)
        return result
    if isinstance(node, list):
        return [_sanitize_schema(item) for item in node]
    return node


def gemini_json_schema(model: type[BaseModel]) -> dict[str, Any]:
    """Return the inlined JSON schema with unsupported keywords removed."""
    schema: dict[str, Any] = _sanitize_schema(inline_json_schema(model))
    return schema


def _error_code(exc: BaseException) -> int | None:
    code = getattr(exc, "code", None)
    return code if isinstance(code, int) else None


def _is_transient(exc: BaseException) -> bool:
    code = _error_code(exc)
    return code is not None and (code == 429 or 500 <= code <= 599)


def _parse_delay(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return max(0.0, float(value))
    if isinstance(value, str):
        text = value.strip()
        if text.endswith("s"):
            text = text[:-1]
        try:
            return max(0.0, float(text))
        except ValueError:
            return None
    return None


def _find_retry_delay(node: Any) -> float | None:
    if isinstance(node, dict):
        for key in ("retryDelay", "retry_delay"):
            if key in node:
                delay = _parse_delay(node[key])
                if delay is not None:
                    return delay
        for value in node.values():
            delay = _find_retry_delay(value)
            if delay is not None:
                return delay
    elif isinstance(node, list):
        for item in node:
            delay = _find_retry_delay(item)
            if delay is not None:
                return delay
    return None


def _retry_delay_seconds(exc: BaseException) -> float | None:
    headers = getattr(getattr(exc, "response", None), "headers", None)
    if headers is not None:
        value = headers.get("retry-after") or headers.get("Retry-After")
        delay = _parse_delay(value)
        if delay is not None:
            return delay
    return _find_retry_delay(getattr(exc, "details", None))


def _response_summary(response: Any) -> str:
    candidates = getattr(response, "candidates", None) or []
    finish_reasons: list[str] = []
    thought_parts = 0
    text_parts = 0
    for candidate in candidates:
        finish_reasons.append(str(getattr(candidate, "finish_reason", None)))
        content = getattr(candidate, "content", None)
        for part in getattr(content, "parts", None) or []:
            if getattr(part, "thought", False):
                thought_parts += 1
            if getattr(part, "text", None):
                text_parts += 1
    usage = getattr(response, "usage_metadata", None)
    feedback = getattr(response, "prompt_feedback", None)
    return (
        f"finish_reasons={finish_reasons} thought_parts={thought_parts} "
        f"text_parts={text_parts} block_reason={getattr(feedback, 'block_reason', None)} "
        f"prompt_tokens={getattr(usage, 'prompt_token_count', None)} "
        f"candidate_tokens={getattr(usage, 'candidates_token_count', None)} "
        f"thought_tokens={getattr(usage, 'thoughts_token_count', None)} "
        f"total_tokens={getattr(usage, 'total_token_count', None)}"
    )


def _response_text(response: Any) -> str:
    text = getattr(response, "text", None)
    if not text:
        summary = _response_summary(response)
        logger.warning("Gemini response contained no answer text (%s)", summary)
        raise ValueError(f"Gemini response contained no answer text ({summary})")
    return str(text)


def _usage_tokens(response: Any) -> tuple[int, int]:
    usage = getattr(response, "usage_metadata", None)
    if usage is None:
        logger.warning("Gemini response has no usage_metadata; recording 0 tokens")
        return 0, 0
    input_tokens = getattr(usage, "prompt_token_count", None)
    output_tokens = getattr(usage, "candidates_token_count", None)
    if input_tokens is None or output_tokens is None:
        logger.warning("Gemini usage_metadata is incomplete; recording 0 for missing counts")
    return int(input_tokens or 0), int(output_tokens or 0)


class GeminiLLM:
    def __init__(
        self,
        api_key: str,
        model_extraction: str,
        model_synthesis: str,
        max_output_tokens: int = 16384,
        *,
        max_retries: int = 3,
        rpm: int | None = None,
        limiter: RateLimiter | None = None,
    ) -> None:
        if max_retries < 0:
            raise ValueError("max_retries must be non-negative")
        self._api_key = api_key
        self._models: dict[str, str] = {
            "extraction": model_extraction,
            "synthesis": model_synthesis,
        }
        self._max_output_tokens = max_output_tokens
        self._max_retries = max_retries
        self._limiter = limiter or RateLimiter(rpm=rpm)
        self._client: Any | None = None

    @staticmethod
    def _load_sdk() -> tuple[Any, Any]:
        # Lazy: google-genai lives in the optional `providers` extra.
        from google import genai
        from google.genai import types

        return genai, types

    def _get_client(self) -> Any:
        if self._client is None:
            genai, _ = self._load_sdk()
            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def _model_for(self, role: Role) -> str:
        return self._models[role]

    async def _generate(self, *, model: str, system: str, user: str, schema: type[T]) -> Any:
        _, types = self._load_sdk()
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_json_schema=gemini_json_schema(schema),
            max_output_tokens=self._max_output_tokens,
        )
        return await self._client_aio().models.generate_content(
            model=model, contents=user, config=config
        )

    def _client_aio(self) -> Any:
        return self._get_client().aio

    async def _call(self, *, model: str, system: str, user: str, schema: type[T]) -> Any:
        for attempt in range(self._max_retries + 1):
            await self._limiter.acquire()
            try:
                return await self._generate(model=model, system=system, user=user, schema=schema)
            except Exception as exc:
                if not _is_transient(exc):
                    raise
                code = _error_code(exc)
                if attempt >= self._max_retries:
                    raise RuntimeError(
                        f"Gemini API request failed after {self._max_retries} retries "
                        f"(status {code})"
                    ) from exc
                reported_delay = _retry_delay_seconds(exc)
                if reported_delay is not None:
                    delay = reported_delay
                    if delay > MAX_RETRY_DELAY_SECONDS:
                        logger.warning(
                            "Gemini reported retry delay %.2fs; capping at %.2fs",
                            delay,
                            MAX_RETRY_DELAY_SECONDS,
                        )
                        delay = MAX_RETRY_DELAY_SECONDS
                else:
                    delay = min(
                        GEMINI_INITIAL_BACKOFF_SECONDS * (2**attempt),
                        MAX_RETRY_DELAY_SECONDS,
                    )
                logger.warning(
                    "Gemini transient error (status %s); retrying in %.2fs (attempt %d/%d)",
                    code,
                    delay,
                    attempt + 1,
                    self._max_retries,
                )
                await asyncio.sleep(delay)
        raise RuntimeError("unreachable")

    async def complete_structured(
        self,
        *,
        role: Role,
        system: str,
        user: str,
        schema: type[T],
    ) -> LLMResult[T]:
        model = self._model_for(role)
        start = time.perf_counter()
        response = await self._call(model=model, system=system, user=user, schema=schema)
        try:
            parsed = schema.model_validate_json(_response_text(response))
        except ValidationError as exc:
            retry_user = f"{user}\n\nYour previous output failed validation:\n{exc}"
            response = await self._call(model=model, system=system, user=retry_user, schema=schema)
            parsed = schema.model_validate_json(_response_text(response))
        latency_ms = (time.perf_counter() - start) * 1000.0
        input_tokens, output_tokens = _usage_tokens(response)
        return LLMResult(
            parsed=parsed,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
        )
