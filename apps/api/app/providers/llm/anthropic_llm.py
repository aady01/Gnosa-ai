from __future__ import annotations

import time
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.providers.llm.base import LLMResult, Role
from app.schemas.common import inline_json_schema

T = TypeVar("T", bound=BaseModel)

TOOL_NAME = "respond"


class AnthropicLLM:
    def __init__(
        self,
        api_key: str,
        model_extraction: str,
        model_synthesis: str,
        max_tokens: int = 4096,
    ) -> None:
        import anthropic

        self._client: Any = anthropic.AsyncAnthropic(api_key=api_key)
        self._models: dict[str, str] = {
            "extraction": model_extraction,
            "synthesis": model_synthesis,
        }
        self._max_tokens = max_tokens

    def _model_for(self, role: Role) -> str:
        return self._models[role]

    async def _call(self, *, model: str, system: str, user: str, schema: type[T]) -> Any:
        tool = {
            "name": TOOL_NAME,
            "description": "Return the structured result.",
            "input_schema": inline_json_schema(schema),
        }
        return await self._client.messages.create(
            model=model,
            max_tokens=self._max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            tools=[tool],
            tool_choice={"type": "tool", "name": TOOL_NAME},
        )

    @staticmethod
    def _tool_input(response: Any) -> dict[str, Any]:
        for block in response.content:
            if getattr(block, "type", None) == "tool_use":
                data: dict[str, Any] = dict(block.input)
                return data
        raise ValueError("model did not return a tool_use block")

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
            parsed = schema.model_validate(self._tool_input(response))
        except ValidationError as exc:
            retry_user = f"{user}\n\nYour previous output failed validation:\n{exc}"
            response = await self._call(model=model, system=system, user=retry_user, schema=schema)
            parsed = schema.model_validate(self._tool_input(response))
        latency_ms = (time.perf_counter() - start) * 1000.0
        usage = response.usage
        return LLMResult(
            parsed=parsed,
            model=model,
            input_tokens=int(getattr(usage, "input_tokens", 0)),
            output_tokens=int(getattr(usage, "output_tokens", 0)),
            latency_ms=latency_ms,
        )
