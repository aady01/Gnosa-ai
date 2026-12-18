from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps" / "api"))

from app.core.config import get_settings  # noqa: E402
from app.providers.llm.factory import get_llm  # noqa: E402


class SmokeAnswer(BaseModel):
    greeting: str
    provider_ok: bool


async def main() -> None:
    settings = get_settings()
    if settings.llm_provider == "fake":
        raise SystemExit(
            "Set LLM_PROVIDER=anthropic or gemini with real keys to run this smoke test."
        )
    client = get_llm(settings)
    result = await client.complete_structured(
        role="synthesis",
        system="Return the schema. Do not add commentary.",
        user="Reply with a short greeting and provider_ok=true.",
        schema=SmokeAnswer,
    )
    print(result.model, result.input_tokens, result.output_tokens, result.parsed)


if __name__ == "__main__":
    asyncio.run(main())
