from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps" / "api"))

from app.core.config import get_settings  # noqa: E402
from app.providers.search.factory import get_search_provider  # noqa: E402


async def main() -> None:
    settings = get_settings()
    if settings.search_provider != "firecrawl":
        raise SystemExit("Set SEARCH_PROVIDER=firecrawl with real keys to run this smoke test.")
    provider = get_search_provider(settings)
    hits = await provider.search("Acme Robotics senior backend interview", limit=3)
    for hit in hits:
        print(hit.url, hit.title, hit.published_at)
    if hits:
        page = await provider.fetch(hits[0].url)
        print("fetched", page.url, len(page.markdown))


if __name__ == "__main__":
    asyncio.run(main())
