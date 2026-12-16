from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from typing import Any

from arq.connections import RedisSettings, create_pool
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.core.config import get_settings
from app.core.deps import get_current_user, get_db_session
from app.core.errors import AppError
from app.db.models.analysis import Analysis
from app.db.models.job_description import JobDescription
from app.db.models.resume import Resume
from app.db.models.revision_map import RevisionMap
from app.db.models.user import User
from app.schemas.api import AnalysisCreate, AnalysisOut, ProgressEvent
from app.schemas.enums import AnalysisStatus, LevelBand, RoleFamily
from app.services.company import normalize

router = APIRouter(prefix="/analyses", tags=["analyses"])


async def enqueue_analysis(analysis_id: uuid.UUID, force_refresh: bool) -> None:
    settings = get_settings()
    redis = await create_pool(RedisSettings.from_dsn(settings.redis_url))
    try:
        await redis.enqueue_job("run_analysis", str(analysis_id), force_refresh)
    finally:
        await redis.aclose()


async def _owned_analysis(session: AsyncSession, user: User, analysis_id: uuid.UUID) -> Analysis:
    analysis = await session.scalar(
        select(Analysis).where(Analysis.id == analysis_id, Analysis.user_id == user.id)
    )
    if analysis is None:
        raise AppError("not_found", "Analysis not found.", 404)
    return analysis


async def _to_out(session: AsyncSession, analysis: Analysis) -> AnalysisOut:
    map_id = await session.scalar(
        select(RevisionMap.id).where(RevisionMap.analysis_id == analysis.id)
    )
    gap = analysis.gap_analysis
    return AnalysisOut(
        id=analysis.id,
        status=analysis.status,
        stage=analysis.stage,
        progress=analysis.progress,
        error=analysis.error,
        gap_analysis=gap,
        map_id=map_id,
        created_at=analysis.created_at,
        finished_at=analysis.finished_at,
    )


async def _queue_or_fail(session: AsyncSession, analysis: Analysis, force_refresh: bool) -> None:
    try:
        await enqueue_analysis(analysis.id, force_refresh)
    except Exception as exc:
        analysis.status = AnalysisStatus.FAILED
        analysis.error = "queue_unavailable"
        await session.commit()
        raise AppError("queue_unavailable", "The job queue is unavailable.", 503) from exc


@router.post("", status_code=202)
async def create_analysis(
    body: AnalysisCreate,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    resume = await session.scalar(
        select(Resume).where(Resume.id == body.resume_id, Resume.user_id == user.id)
    )
    if resume is None:
        raise AppError("not_found", "Resume not found.", 404)
    jd = JobDescription(
        user_id=user.id,
        source_url=str(body.jd_url) if body.jd_url else None,
        raw_text=body.jd_text or "",
        company=body.company,
        company_norm=normalize(body.company),
        role_title=body.role_title,
        role_family=body.role_family or RoleFamily.GENERIC_SWE,
        level_band=body.level_band or LevelBand.UNKNOWN,
    )
    session.add(jd)
    await session.flush()
    analysis = Analysis(
        user_id=user.id,
        resume_id=resume.id,
        jd_id=jd.id,
        status=AnalysisStatus.QUEUED,
    )
    session.add(analysis)
    await session.commit()
    await session.refresh(analysis)
    await _queue_or_fail(session, analysis, body.force_refresh)
    return {"id": analysis.id, "status": analysis.status}


@router.get("/{analysis_id}", response_model=AnalysisOut)
async def get_analysis(
    analysis_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> AnalysisOut:
    analysis = await _owned_analysis(session, user, analysis_id)
    return await _to_out(session, analysis)


@router.get("/{analysis_id}/events")
async def analysis_events(
    analysis_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> EventSourceResponse:
    analysis = await _owned_analysis(session, user, analysis_id)
    initial = ProgressEvent(
        analysis_id=analysis.id,
        status=analysis.status,
        stage=analysis.stage,
        progress=analysis.progress,
        message=f"Status: {analysis.status.value}",
        at=analysis.created_at,
    )

    async def stream() -> AsyncIterator[dict[str, str]]:
        yield {"event": "progress", "data": initial.model_dump_json()}
        if analysis.status in (AnalysisStatus.SUCCEEDED, AnalysisStatus.FAILED):
            return
        from redis.asyncio import from_url

        client = from_url(get_settings().redis_url)  # type: ignore[no-untyped-call]
        pubsub = client.pubsub()
        channel = f"analysis:{analysis_id}"
        try:
            await pubsub.subscribe(channel)
            deadline = asyncio.get_running_loop().time() + 1800
            while asyncio.get_running_loop().time() < deadline:
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if message is None:
                    continue
                data = message.get("data")
                if not isinstance(data, bytes | str):
                    continue
                event = ProgressEvent.model_validate_json(data)
                yield {"event": "progress", "data": event.model_dump_json()}
                if event.status in (AnalysisStatus.SUCCEEDED, AnalysisStatus.FAILED):
                    return
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()
            await client.aclose()

    return EventSourceResponse(stream(), ping=15)


@router.post("/{analysis_id}/re-research", status_code=202)
async def re_research(
    analysis_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    old = await _owned_analysis(session, user, analysis_id)
    analysis = Analysis(
        user_id=user.id,
        resume_id=old.resume_id,
        jd_id=old.jd_id,
        status=AnalysisStatus.QUEUED,
    )
    session.add(analysis)
    await session.commit()
    await session.refresh(analysis)
    await _queue_or_fail(session, analysis, True)
    return {"id": analysis.id, "status": analysis.status}
