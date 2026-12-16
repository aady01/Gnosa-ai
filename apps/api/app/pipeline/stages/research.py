from __future__ import annotations

import asyncio
import hashlib
import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.core.errors import UserFacingError
from app.db.models.analysis import Analysis
from app.db.models.interview_record import InterviewRecord
from app.db.models.research_run import ResearchRun
from app.db.models.source import Source
from app.pipeline.context import PipelineContext, PipelineState
from app.pipeline.prompts import load_prompt
from app.providers.search.base import FetchedPage, SearchHit
from app.schemas.enums import RunStatus
from app.schemas.research import ExtractedRecords
from app.services.dedup import DedupableRecord, Representative, assign_clusters
from app.services.urls import canonical_url, domain_of

MAX_CONCURRENT_FETCHES = 4
EMBED_BATCH = 64


def build_queries(ctx: PipelineContext, state: PipelineState) -> list[str]:
    year = ctx.now().year
    company = state.company
    level_label = str(state.level_band).replace("_", " ") if state.level_band else ""
    family = str(state.role_family).replace("_", " ")
    queries = [
        f"{company} {state.role_title} interview process",
        f"{company} {family} interview questions {year}",
    ]
    if level_label and level_label != "unknown":
        queries.append(f"{company} {level_label} software engineer interview experience")
    queries.extend(
        [
            f"{company} interview new round format {year}",
            f"{company} interview recent changes AI allowed round",
        ]
    )
    skills = state.parsed_jd.required_skills[:3] if state.parsed_jd else []
    queries.extend(f"{company} {skill} interview questions" for skill in skills)
    return queries[: ctx.settings.research_max_queries]


def _normalize(text: str) -> str:
    return " ".join(text.split()).lower()


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _split_page(text: str, size: int) -> list[str]:
    pieces: list[str] = []
    remaining = text
    while remaining:
        if len(remaining) <= size:
            pieces.append(remaining)
            break
        cut = remaining.rfind("\n\n", 0, size)
        if cut < size // 2:
            cut = size
        pieces.append(remaining[:cut])
        remaining = remaining[cut:].lstrip()
    return pieces


async def _cached_run(ctx: PipelineContext, state: PipelineState) -> ResearchRun | None:
    async with ctx.sessionmaker() as session:
        result = await session.execute(
            select(ResearchRun)
            .where(
                ResearchRun.company_norm == state.company_norm,
                ResearchRun.role_family == state.role_family,
                ResearchRun.level_band == state.level_band,
                ResearchRun.status == RunStatus.SUCCEEDED,
                ResearchRun.expires_at > ctx.now(),
            )
            .order_by(ResearchRun.finished_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()


async def _link(ctx: PipelineContext, state: PipelineState, run: ResearchRun) -> None:
    state.research_run_id = run.id
    async with ctx.sessionmaker() as session:
        analysis = await session.get(Analysis, ctx.analysis_id)
        if analysis is None:
            raise LookupError("analysis disappeared")
        analysis.research_run_id = run.id
        await session.commit()


async def _acquire_lock(ctx: PipelineContext, state: PipelineState) -> Any:
    key = f"research:{state.company_norm}:{state.role_family}:{state.level_band}"
    lock = ctx.redis.lock(key, timeout=900, blocking_timeout=1)
    acquired = await lock.acquire()
    if not acquired:
        deadline = ctx.now() + timedelta(minutes=15)
        while not acquired:
            if ctx.now() > deadline:
                raise UserFacingError(
                    "invalid_request",
                    "Another research run is still in progress. Try again shortly.",
                    503,
                )
            await asyncio.sleep(0.5)
            acquired = await lock.acquire()
    return lock


async def _fetch_pages(ctx: PipelineContext, hits: list[SearchHit]) -> list[FetchedPage]:
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_FETCHES)

    async def one(hit: SearchHit) -> FetchedPage | None:
        async with semaphore:
            try:
                return await ctx.search.fetch(hit.url)
            except Exception:
                return None

    results = await asyncio.gather(*(one(hit) for hit in hits))
    return [page for page in results if page is not None]


def _postprocess(
    ctx: PipelineContext,
    raw: ExtractedRecords,
    page: FetchedPage,
    source: Source,
) -> list[InterviewRecord]:
    body = _normalize(page.markdown)
    kept: list[InterviewRecord] = []
    seen: set[str] = set()
    for record in raw.records:
        if _normalize(record.evidence_snippet) not in body:
            continue
        topics = [key for key in record.topic_keys if key in ctx.taxonomy]
        reported = record.reported_date or page.published_at
        text_hash = _hash(record.text.lower())
        if text_hash in seen:
            continue
        seen.add(text_hash)
        kept.append(
            InterviewRecord(
                id=uuid.uuid4(),
                source_id=source.id,
                research_run_id=None,
                company_norm="",
                role_family=record.role_family,
                level_band=record.level_band,
                record_type=record.record_type,
                round_type=record.round_type,
                text=record.text,
                text_hash=text_hash,
                topic_keys=topics,
                evidence_snippet=record.evidence_snippet[:400],
                reported_date=reported,
                confidence=record.confidence,
                embedding=[],
            )
        )
    return kept


async def _store_records(
    ctx: PipelineContext, state: PipelineState, run_id: uuid.UUID, records: list[InterviewRecord]
) -> int:
    if not records:
        return 0
    embeddings: list[list[float]] = []
    for start in range(0, len(records), EMBED_BATCH):
        batch = records[start : start + EMBED_BATCH]
        result = await ctx.embedder.embed([record.text for record in batch], input_type="document")
        embeddings.extend(result)
    for record, embedding in zip(records, embeddings, strict=True):
        record.embedding = embedding
        record.research_run_id = run_id
        record.company_norm = state.company_norm
        record.role_family = state.role_family
        record.level_band = state.level_band

    async with ctx.sessionmaker() as session:
        existing = await session.execute(
            select(InterviewRecord.cluster_id, InterviewRecord.embedding).where(
                InterviewRecord.company_norm == state.company_norm,
                InterviewRecord.cluster_id.is_not(None),
            )
        )
        reps_by_cluster: dict[uuid.UUID, list[float]] = {}
        for cluster_id, embedding in existing.all():
            if cluster_id is not None and cluster_id not in reps_by_cluster:
                reps_by_cluster[cluster_id] = list(embedding)
        reps = [
            Representative(cluster_id, state.company_norm, embedding)
            for cluster_id, embedding in reps_by_cluster.items()
        ]
        dedupable = [
            DedupableRecord(
                company_norm=state.company_norm,
                confidence=record.confidence,
                reported_date=record.reported_date,
                embedding=record.embedding,
            )
            for record in records
        ]
        assign_clusters(dedupable, reps, ctx.settings.dedup_threshold)
        for record, dedup in zip(records, dedupable, strict=True):
            record.cluster_id = dedup.cluster_id

        values = [
            {
                "id": record.id,
                "source_id": record.source_id,
                "research_run_id": run_id,
                "company_norm": record.company_norm,
                "role_family": record.role_family.value,
                "level_band": record.level_band.value,
                "record_type": record.record_type.value,
                "round_type": record.round_type.value if record.round_type else None,
                "text": record.text,
                "text_hash": record.text_hash,
                "topic_keys": record.topic_keys,
                "evidence_snippet": record.evidence_snippet,
                "reported_date": record.reported_date,
                "confidence": record.confidence,
                "cluster_id": record.cluster_id,
                "embedding": record.embedding,
            }
            for record in records
        ]
        statement = pg_insert(InterviewRecord).values(values)
        statement = statement.on_conflict_do_nothing(index_elements=["source_id", "text_hash"])
        insert_result = await session.execute(statement)
        await session.commit()
    return int(getattr(insert_result, "rowcount", 0) or 0)


async def _extract_source(
    ctx: PipelineContext, page: FetchedPage, source: Source
) -> tuple[list[InterviewRecord], int]:
    records: list[InterviewRecord] = []
    tokens = 0
    for piece in _split_page(page.markdown, ctx.settings.extract_chars):
        result = await ctx.llm.complete_structured(
            role="extraction",
            system=load_prompt("extract_interview_records"),
            user=f"PAGE_URL: {page.url}\n\n{piece}",
            schema=ExtractedRecords,
        )
        tokens += result.input_tokens + result.output_tokens
        records.extend(_postprocess(ctx, result.parsed, page, source))
    return records, tokens


async def _upsert_source(
    ctx: PipelineContext, page: FetchedPage, content_hash: str
) -> tuple[Source, bool]:
    url = canonical_url(page.url)
    async with ctx.sessionmaker() as session:
        source = await session.scalar(select(Source).where(Source.url == url))
        records_exist = False
        if source is not None:
            records_exist = bool(
                await session.scalar(
                    select(InterviewRecord.id)
                    .where(InterviewRecord.source_id == source.id)
                    .limit(1)
                )
            )
            unchanged = source.content_hash == content_hash and records_exist
            source.title = page.title
            source.published_at = page.published_at
            source.content_hash = content_hash
            source.fetched_at = ctx.now()
            await session.commit()
            return source, unchanged
        source = Source(
            url=url,
            domain=domain_of(url),
            title=page.title,
            published_at=page.published_at,
            content_hash=content_hash,
        )
        session.add(source)
        await session.commit()
        await session.refresh(source)
        return source, False


async def run_research(ctx: PipelineContext, state: PipelineState) -> None:
    if not ctx.force_refresh:
        cached = await _cached_run(ctx, state)
        if cached is not None:
            await _link(ctx, state, cached)
            await ctx.reporter.update("research", 70, "Reused a recent research run")
            return

    lock = await _acquire_lock(ctx, state)
    try:
        if not ctx.force_refresh:
            cached = await _cached_run(ctx, state)
            if cached is not None:
                await _link(ctx, state, cached)
                await ctx.reporter.update("research", 70, "Reused a recent research run")
                return
        await _run_research(ctx, state)
    finally:
        try:
            await lock.release()
        except Exception:
            pass


async def _run_research(ctx: PipelineContext, state: PipelineState) -> None:
    async with ctx.sessionmaker() as session:
        run = ResearchRun(
            company_norm=state.company_norm,
            role_family=state.role_family,
            level_band=state.level_band,
            status=RunStatus.RUNNING,
            started_at=ctx.now(),
            stats={"queries": 0, "pages_fetched": 0, "records_stored": 0, "tokens": 0},
        )
        session.add(run)
        await session.commit()
        await session.refresh(run)
        run_id = run.id
    state.research_run_id = run_id
    async with ctx.sessionmaker() as session:
        analysis = await session.get(Analysis, ctx.analysis_id)
        if analysis is not None:
            analysis.research_run_id = run_id
            await session.commit()

    try:
        tokens = 0
        queries = build_queries(ctx, state)
        hits: dict[str, SearchHit] = {}
        for query in queries:
            for hit in await ctx.search.search(query, limit=10):
                hits.setdefault(canonical_url(hit.url), hit)
        ordered = sorted(hits.values(), key=_recency_key)[: ctx.settings.research_max_pages]
        pages = await _fetch_pages(ctx, ordered)

        stored = 0
        for page in pages:
            content_hash = _hash(page.markdown)
            source, unchanged = await _upsert_source(ctx, page, content_hash)
            if unchanged:
                continue
            extracted, page_tokens = await _extract_source(ctx, page, source)
            tokens += page_tokens
            for record in extracted:
                record.research_run_id = run_id
                record.company_norm = state.company_norm
                record.role_family = state.role_family
                record.level_band = state.level_band
                # store one at a time so cluster representatives stay fresh
                stored += await _store_records(ctx, state, run_id, [record])

        warning = "no_records" if stored == 0 else None
        expires = ctx.now() + timedelta(days=1 if stored == 0 else ctx.settings.research_ttl_days)
        stats: dict[str, Any] = {
            "queries": len(queries),
            "pages_fetched": len(pages),
            "records_stored": stored,
            "tokens": tokens,
        }
        if warning:
            stats["warning"] = warning
        async with ctx.sessionmaker() as session:
            finished_run = await session.get(ResearchRun, run_id)
            if finished_run is not None:
                finished_run.status = RunStatus.SUCCEEDED
                finished_run.finished_at = ctx.now()
                finished_run.expires_at = expires
                finished_run.stats = stats
                await session.commit()
        await ctx.reporter.update("research", 70, f"Collected {stored} interview records")
    except Exception:
        async with ctx.sessionmaker() as session:
            failed_run = await session.get(ResearchRun, run_id)
            if failed_run is not None:
                failed_run.status = RunStatus.FAILED
                failed_run.finished_at = ctx.now()
                await session.commit()
        raise


def _recency_key(hit: SearchHit) -> tuple[int, int]:
    if hit.published_at is None:
        return (1, 0)
    return (0, -hit.published_at.toordinal())
