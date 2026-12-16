from __future__ import annotations

import logging
import uuid

from sqlalchemy import select

from app.core.errors import UserFacingError
from app.db.models.analysis import Analysis
from app.db.models.job_description import JobDescription
from app.db.models.resume import Resume
from app.pipeline.context import PipelineContext, PipelineState
from app.pipeline.stages.build_map import run_build_map
from app.pipeline.stages.gap import run_gap_analysis
from app.pipeline.stages.infer_topics import run_infer_topics
from app.pipeline.stages.parse_inputs import run_parse_inputs
from app.pipeline.stages.research import run_research
from app.pipeline.stages.verify import run_verify
from app.schemas.enums import AnalysisStatus

logger = logging.getLogger(__name__)

STAGES = (
    ("parse_inputs", 0, 15, run_parse_inputs),
    ("gap_analysis", 15, 30, run_gap_analysis),
    ("research", 30, 70, run_research),
    ("infer_topics", 70, 80, run_infer_topics),
    ("build_map", 80, 92, run_build_map),
    ("verify", 92, 100, run_verify),
)


async def load_state(ctx: PipelineContext) -> PipelineState:
    async with ctx.sessionmaker() as session:
        analysis = await session.get(Analysis, ctx.analysis_id)
        if analysis is None:
            raise LookupError(f"analysis {ctx.analysis_id} not found")
        resume = await session.get(Resume, analysis.resume_id)
        jd = await session.get(JobDescription, analysis.jd_id)
        if resume is None or jd is None:
            raise LookupError("analysis is missing its resume or job description")
        return PipelineState(
            user_id=analysis.user_id,
            resume_id=analysis.resume_id,
            jd_id=analysis.jd_id,
            resume_text=resume.raw_text,
            jd_text=jd.raw_text,
            company=jd.company,
            company_norm=jd.company_norm,
            role_title=jd.role_title,
            role_family=jd.role_family,
            level_band=jd.level_band,
        )


async def _set_running(ctx: PipelineContext) -> None:
    async with ctx.sessionmaker() as session:
        analysis = await session.get(Analysis, ctx.analysis_id)
        if analysis is None:
            raise LookupError(f"analysis {ctx.analysis_id} not found")
        analysis.status = AnalysisStatus.RUNNING
        analysis.started_at = ctx.now()
        analysis.progress = 0
        analysis.error = None
        await session.commit()


async def _set_finished(ctx: PipelineContext, status: AnalysisStatus, error: str | None) -> None:
    async with ctx.sessionmaker() as session:
        analysis = await session.get(Analysis, ctx.analysis_id)
        if analysis is None:
            return
        analysis.status = status
        analysis.error = error
        analysis.finished_at = ctx.now()
        if status == AnalysisStatus.SUCCEEDED:
            analysis.progress = 100
        await session.commit()


async def run_pipeline(ctx: PipelineContext) -> None:
    state = await load_state(ctx)
    await _set_running(ctx)
    stage = "parse_inputs"
    try:
        for stage, start, _end, function in STAGES:
            state.current_stage = stage
            await ctx.reporter.update(stage, start, f"Running {stage}")
            await function(ctx, state)
        await _set_finished(ctx, AnalysisStatus.SUCCEEDED, None)
        await ctx.reporter.update("verify", 100, "Analysis complete")
    except Exception as exc:
        logger.exception("analysis %s failed in stage %s", ctx.analysis_id, stage)
        if isinstance(exc, UserFacingError):
            message = exc.message
        else:
            message = f"{stage} failed: {type(exc).__name__}"
        await _set_finished(ctx, AnalysisStatus.FAILED, message)
        await ctx.reporter.update(stage, 100, message)


async def analysis_exists(ctx: PipelineContext) -> bool:
    async with ctx.sessionmaker() as session:
        result = await session.execute(select(Analysis.id).where(Analysis.id == ctx.analysis_id))
        return result.scalar_one_or_none() is not None


def _parse_uuid(value: str | uuid.UUID) -> uuid.UUID:
    return value if isinstance(value, uuid.UUID) else uuid.UUID(value)
