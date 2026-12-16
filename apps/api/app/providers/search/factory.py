from __future__ import annotations

from app.core.config import Settings
from app.providers.search.base import SearchProvider
from app.providers.search.fake import FakeSearchProvider
from app.providers.search.firecrawl import FirecrawlSearchProvider


def get_search_provider(settings: Settings) -> SearchProvider:
    if settings.search_provider == "firecrawl":
        return FirecrawlSearchProvider(api_key=settings.firecrawl_api_key)
    return FakeSearchProvider()
