from __future__ import annotations

import json

from app.db.models.analysis import Analysis
from app.pipeline.context import PipelineContext, PipelineState
from app.pipeline.prompts import load_prompt
from app.schemas.resume import GapAnalysis


async def run_gap_analysis(ctx: PipelineContext, state: PipelineState) -> None:
    if state.parsed_jd is None:
        raise LookupError("job description was not parsed before gap analysis")
    payload = {
        "resume": state.parsed_resume.model_dump(mode="json") if state.parsed_resume else None,
        "job_description": state.parsed_jd.model_dump(mode="json"),
        "jd_text": state.jd_text,
    }
    result = await ctx.llm.complete_structured(
        role="synthesis",
        system=load_prompt("gap_analysis"),
        user=json.dumps(payload),
        schema=GapAnalysis,
    )
    state.gap_analysis = result.parsed
    async with ctx.sessionmaker() as session:
        analysis = await session.get(Analysis, ctx.analysis_id)
        if analysis is None:
            raise LookupError("analysis disappeared")
        analysis.gap_analysis = result.parsed.model_dump(mode="json")
        await session.commit()
    await ctx.reporter.update("gap_analysis", 30, "Compared resume with the job description")
