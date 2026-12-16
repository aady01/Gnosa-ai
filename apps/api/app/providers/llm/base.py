from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

from pydantic import BaseModel

Role = Literal["extraction", "synthesis"]


@dataclass(frozen=True)
class LLMResult[T: BaseModel]:
    parsed: T
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: float


class LLMClient(Protocol):
    async def complete_structured[T: BaseModel](
        self,
        *,
        role: Role,
        system: str,
        user: str,
        schema: type[T],
    ) -> LLMResult[T]: ...
