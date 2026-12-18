from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy import delete

from app.core.errors import UserFacingError
from app.db.models.job_description import JobDescription
from app.db.models.resume import Resume, ResumeChunk
from app.pipeline.context import PipelineContext, PipelineState
from app.pipeline.prompts import load_prompt
from app.providers.embeddings.base import embed_in_batches
from app.providers.search.base import BlockedDomainError
from app.schemas.enums import LevelBand, RoleFamily
from app.schemas.jd import JDParsed
from app.schemas.resume import ResumeParsed
from app.services import pii
from app.services.company import normalize

MAX_CHUNK_CHARS = 1200


def _section_chunks(section: str, lines: Iterable[str]) -> list[tuple[str, str]]:
    chunks: list[tuple[str, str]] = []
    buffer: list[str] = []
    size = 0
    for line in lines:
        text = line.strip()
        if not text:
            continue
        if size + len(text) + 1 > MAX_CHUNK_CHARS and buffer:
            chunks.append((section, "\n".join(buffer)))
            buffer, size = [], 0
        buffer.append(text)
        size += len(text) + 1
    if buffer:
        chunks.append((section, "\n".join(buffer)))
    return chunks


def chunk_resume(parsed: ResumeParsed) -> list[tuple[str, str]]:
    chunks: list[tuple[str, str]] = []
    for item in parsed.experience:
        header = f"{item.title} at {item.company}"
        dates = " ".join(filter(None, [item.start, item.end]))
        chunks.extend(_section_chunks("experience", [header, dates, *item.bullets]))
    for project in parsed.projects:
        header = f"{project.name} ({', '.join(project.tech)})"
        chunks.extend(_section_chunks("project", [header, *project.bullets]))
    if parsed.skills:
        chunks.extend(_section_chunks("skills", [", ".join(parsed.skills)]))
    if parsed.education:
        chunks.extend(_section_chunks("education", parsed.education))
    return chunks


async def run_parse_inputs(ctx: PipelineContext, state: PipelineState) -> None:
    redacted = pii.redact(state.resume_text)
    resume_result = await ctx.llm.complete_structured(
        role="extraction",
        system=load_prompt("parse_resume"),
        user=redacted,
        schema=ResumeParsed,
    )
    parsed_resume = resume_result.parsed
    state.parsed_resume = parsed_resume

    jd_text = state.jd_text
    if not jd_text.strip():
        source_url = await _jd_url(ctx, state)
        try:
            page = await ctx.search.fetch(source_url)
        except BlockedDomainError as exc:
            raise UserFacingError(
                "invalid_request",
                "The job description URL is on a blocked domain. Paste the text instead.",
                422,
            ) from exc
        except Exception as exc:
            raise UserFacingError(
                "invalid_request",
                "The job description URL could not be fetched. Paste the text instead.",
                422,
            ) from exc
        jd_text = page.markdown
    if not 200 <= len(jd_text) <= 20000:
        raise UserFacingError(
            "invalid_request",
            "The job description text must be between 200 and 20000 characters.",
            422,
        )
    state.jd_text = jd_text

    allowed = ", ".join(ctx.taxonomy.keys)
    jd_result = await ctx.llm.complete_structured(
        role="extraction",
        system=load_prompt("parse_jd") + "\nAllowed topic keys: " + allowed,
        user=jd_text,
        schema=JDParsed,
    )
    parsed_jd = jd_result.parsed
    parsed_jd.topic_keys = [key for key in parsed_jd.topic_keys if key in ctx.taxonomy]
    state.parsed_jd = parsed_jd

    chunks = chunk_resume(parsed_resume)
    embeddings = await embed_in_batches(
        ctx.embedder,
        [text for _, text in chunks],
        batch_size=ctx.settings.embedding_batch_size,
        input_type="document",
    )

    async with ctx.sessionmaker() as session:
        resume = await session.get(Resume, state.resume_id)
        jd = await session.get(JobDescription, state.jd_id)
        if resume is None or jd is None:
            raise LookupError("resume or job description disappeared")
        resume.parsed = parsed_resume.model_dump(mode="json")
        if state.level_band is None or state.level_band == LevelBand.UNKNOWN:
            jd.level_band = parsed_jd.level_band
            state.level_band = parsed_jd.level_band
        if state.role_family is None or state.role_family == RoleFamily.GENERIC_SWE:
            jd.role_family = parsed_jd.role_family
            state.role_family = parsed_jd.role_family
        jd.raw_text = jd_text
        jd.company_norm = normalize(jd.company)
        jd.parsed = parsed_jd.model_dump(mode="json")
        state.company_norm = jd.company_norm

        await session.execute(delete(ResumeChunk).where(ResumeChunk.resume_id == resume.id))
        for position, ((section, text), embedding) in enumerate(
            zip(chunks, embeddings, strict=True)
        ):
            session.add(
                ResumeChunk(
                    resume_id=resume.id,
                    section=section,
                    position=position,
                    text=text,
                    embedding=embedding,
                )
            )
        await session.commit()

    await ctx.reporter.update("parse_inputs", 15, "Parsed resume and job description")


async def _jd_url(ctx: PipelineContext, state: PipelineState) -> str:
    from app.db.models.job_description import JobDescription as JD

    async with ctx.sessionmaker() as session:
        jd = await session.get(JD, state.jd_id)
        if jd is None or not jd.source_url:
            raise LookupError("job description has no text and no URL")
        return str(jd.source_url)
