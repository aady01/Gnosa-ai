from __future__ import annotations

from typing import TypeVar

from pydantic import BaseModel

from app.providers.llm.base import LLMResult, Role
from app.providers.llm.fake_data import Responder, default_responders

T = TypeVar("T", bound=BaseModel)


class FakeLLM:
    def __init__(self, responders: dict[type[BaseModel], Responder] | None = None) -> None:
        self._responders = responders if responders is not None else default_responders()
        self.calls: list[tuple[str, str, str]] = []

    def register(self, schema: type[BaseModel], responder: Responder) -> None:
        self._responders[schema] = responder

    async def complete_structured(
        self,
        *,
        role: Role,
        system: str,
        user: str,
        schema: type[T],
    ) -> LLMResult[T]:
        self.calls.append((role, system, user))
        responder = self._responders.get(schema)
        if responder is None:
            raise LookupError(f"no fake responder registered for {schema.__name__}")
        raw = responder(system, user)
        parsed = schema.model_validate(raw)
        return LLMResult(
            parsed=parsed,
            model="fake",
            input_tokens=len(system + user) // 4,
            output_tokens=len(parsed.model_dump_json()) // 4,
            latency_ms=0.0,
        )
