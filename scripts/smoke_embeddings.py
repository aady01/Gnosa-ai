from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps" / "api"))

from app.core.config import get_settings  # noqa: E402
from app.providers.embeddings.factory import get_embedding_provider  # noqa: E402


async def main() -> None:
    settings = get_settings()
    if settings.embedding_provider == "fake":
        raise SystemExit("Set EMBEDDING_PROVIDER=voyage with real keys to run this smoke test.")
    provider = get_embedding_provider(settings)
    vectors = await provider.embed(
        ["backend interview questions", "system design"], input_type="query"
    )
    print("dim", provider.dim, "count", len(vectors), "lengths", [len(v) for v in vectors])


if __name__ == "__main__":
    asyncio.run(main())
