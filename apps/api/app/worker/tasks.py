from __future__ import annotations

import logging
import uuid
from typing import Any

from app.core.config import get_settings
from app.db.models.analysis import Analysis
from app.pipeline.context import PipelineContext
from app.pipeline.progress import ProgressReporter
from app.pipeline.runner import run_pipeline
from app.providers.embeddings.factory import get_embedding_provider
from app.providers.llm.factory import get_llm
from app.providers.search.base import GuardedSearchProvider
from app.providers.search.factory import get_search_provider
from app.providers.storage.factory import get_storage
from app.schemas.enums import AnalysisStatus
from app.services.taxonomy import load_resources, load_role_priors, load_taxonomy

logger = logging.getLogger(__name__)


def build_context(
    runtime: dict[str, Any], analysis_id: uuid.UUID, force_refresh: bool
) -> PipelineContext:
    settings = runtime["settings"]
    return PipelineContext(
        sessionmaker=runtime["sessionmaker"],
        settings=settings,
        llm=runtime["llm"],
        embedder=runtime["embedder"],
        search=runtime["search"],
        storage=runtime["storage"],
        redis=runtime["redis"],
        taxonomy=load_taxonomy(),
        priors=load_role_priors(),
        resources=load_resources(),
        reporter=ProgressReporter(
            sessionmaker=runtime["sessionmaker"],
            redis=runtime["redis"],
            analysis_id=analysis_id,
        ),
        analysis_id=analysis_id,
        force_refresh=force_refresh,
        now=runtime.get("now", __import__("app.core.clock", fromlist=["now"]).now),
    )


async def run_analysis(ctx: dict[str, Any], analysis_id: str, force_refresh: bool = False) -> None:
    identifier = uuid.UUID(str(analysis_id))
    async with ctx["sessionmaker"]() as session:
        analysis = await session.get(Analysis, identifier)
        if analysis is None:
            logger.warning("analysis %s not found; skipping", identifier)
            return
        if analysis.status != AnalysisStatus.QUEUED:
            logger.info("analysis %s is %s; skipping", identifier, analysis.status)
            return
    await run_pipeline(build_context(ctx, identifier, force_refresh))


def runtime_from_settings() -> dict[str, Any]:
    from redis.asyncio import from_url

    from app.db.session import get_sessionmaker

    settings = get_settings()
    search = GuardedSearchProvider(
        get_search_provider(settings), tuple(settings.blocked_domain_list)
    )
    return {
        "settings": settings,
        "sessionmaker": get_sessionmaker(),
        "llm": get_llm(settings),
        "embedder": get_embedding_provider(settings),
        "search": search,
        "storage": get_storage(settings),
        "redis": from_url(settings.redis_url),  # type: ignore[no-untyped-call]
    }
