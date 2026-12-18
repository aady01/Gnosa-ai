from __future__ import annotations

import re
from typing import Any

from sqlalchemy import select, text

from app.db.models.resume import ResumeChunk
from app.pipeline.context import PipelineContext, PipelineState, TopicCandidate
from app.providers.embeddings.base import embed_in_batches
from app.retrieval.filters import (
    RetrievalFilters,
    build_filters,
    default_level_bands,
    default_role_families,
)
from app.retrieval.hybrid import RetrievedRecord, hybrid_search
from app.schemas.enums import TopicOrigin
from app.services import scoring
from app.services.dedup import cosine
from app.services.taxonomy import Topic, role_prior


def _filters(ctx: PipelineContext, state: PipelineState, **kwargs: Any) -> RetrievalFilters:
    values: dict[str, Any] = {
        "company_norm": state.company_norm,
        "role_families": default_role_families(state.role_family),
        "level_bands": default_level_bands(state.level_band),
    }
    values.update(kwargs)
    return RetrievalFilters(**values)


def _matches(keywords: list[str], text_value: str) -> bool:
    lowered = text_value.lower()
    return any(re.search(rf"\b{re.escape(keyword.lower())}\b", lowered) for keyword in keywords)


def _resume_texts(state: PipelineState) -> tuple[str, str]:
    experience: list[str] = []
    skills: list[str] = []
    parsed = state.parsed_resume
    if parsed is not None:
        for item in parsed.experience:
            experience.extend([item.title, item.company, *item.bullets])
        for project in parsed.projects:
            experience.extend([project.name, *project.tech, *project.bullets])
        skills.extend(parsed.skills)
    return "\n".join(experience), "\n".join(skills)


async def _evidence_topics(ctx: PipelineContext, state: PipelineState) -> set[str]:
    clause, params = build_filters(_filters(ctx, state), ctx.now().date())
    query = f"SELECT DISTINCT unnest(topic_keys) AS topic_key FROM interview_records WHERE {clause}"
    async with ctx.sessionmaker() as session:
        rows = await session.execute(text(query), params)
        return {row[0] for row in rows.all()}


async def _untagged(ctx: PipelineContext, state: PipelineState) -> int:
    clause, params = build_filters(_filters(ctx, state), ctx.now().date())
    query = f"SELECT count(*) FROM interview_records WHERE {clause} AND cardinality(topic_keys) = 0"
    async with ctx.sessionmaker() as session:
        return int(await session.scalar(text(query), params) or 0)


async def _resume_chunks(ctx: PipelineContext, state: PipelineState) -> list[list[float]]:
    async with ctx.sessionmaker() as session:
        rows = await session.execute(
            select(ResumeChunk.embedding).where(ResumeChunk.resume_id == state.resume_id)
        )
        return [list(embedding) for (embedding,) in rows.all()]


async def _search_topic(
    ctx: PipelineContext,
    state: PipelineState,
    topic: Topic,
    query: str,
    query_vector: list[float],
) -> list[RetrievedRecord]:
    async with ctx.sessionmaker() as session:
        return await hybrid_search(
            session,
            ctx.embedder,
            query=query,
            query_vector=query_vector,
            filters=_filters(ctx, state, topic_keys=[topic.key]),
            limit=10,
            today=ctx.now().date(),
        )


async def run_infer_topics(ctx: PipelineContext, state: PipelineState) -> None:
    if state.parsed_jd is None:
        raise LookupError("job description was not parsed")
    in_jd_keys = set(state.parsed_jd.topic_keys)
    prior_keys = {
        topic.key
        for topic in ctx.taxonomy.topics
        if role_prior(ctx.priors, state.role_family, state.level_band, topic.key)
        >= ctx.settings.role_prior_min
    }
    evidence_keys = await _evidence_topics(ctx, state)
    candidate_keys = in_jd_keys | prior_keys | evidence_keys
    state.untagged_records = await _untagged(ctx, state)

    topics = [topic for key in candidate_keys if (topic := ctx.taxonomy.get(key))]

    chunk_embeddings = await _resume_chunks(ctx, state)
    experience_text, skills_text = _resume_texts(state)
    topic_queries = [f"{topic.name} {' '.join(topic.keywords[:5])}" for topic in topics]
    query_vectors = (
        await embed_in_batches(
            ctx.embedder,
            topic_queries,
            batch_size=ctx.settings.embedding_batch_size,
            input_type="query",
        )
        if topic_queries
        else []
    )

    candidates: list[TopicCandidate] = []
    for topic, query, vector in zip(topics, topic_queries, query_vectors, strict=True):
        evidence = await _search_topic(ctx, state, topic, query, vector)
        n_sources = len({item.record.source_id for item in evidence})
        avg_confidence = (
            sum(item.record.confidence for item in evidence) / len(evidence) if evidence else 0.0
        )
        max_cosine = max((cosine(vector, chunk) for chunk in chunk_embeddings), default=0.0)
        strength = scoring.resume_strength(
            _matches(topic.keywords, experience_text),
            _matches(topic.keywords, skills_text),
            max_cosine,
        )
        gap = scoring.gap_from_strength(strength)
        role_value = role_prior(ctx.priors, state.role_family, state.level_band, topic.key)
        in_jd = topic.key in in_jd_keys
        priority = scoring.priority(in_jd, role_value, n_sources, gap)
        if evidence:
            origin = TopicOrigin.REPORTED_IN_INTERVIEWS
        elif in_jd:
            origin = TopicOrigin.IN_JD
        else:
            origin = TopicOrigin.INFERRED_FROM_ROLE
        candidates.append(
            TopicCandidate(
                topic=topic,
                in_jd=in_jd,
                n_sources=n_sources,
                avg_confidence=avg_confidence,
                strength=strength,
                gap=gap,
                priority=priority,
                bucket=scoring.bucket(priority),
                est_hours=scoring.est_hours(topic.base_hours, gap),
                confidence=scoring.confidence(in_jd, n_sources, avg_confidence),
                origin=origin,
                evidence=evidence,
            )
        )

    candidates.sort(key=lambda candidate: candidate.priority, reverse=True)
    kept = candidates[: ctx.settings.map_max_nodes]
    kept_keys = {candidate.topic.key for candidate in kept}
    for candidate in candidates[ctx.settings.map_max_nodes :]:
        if (
            candidate.origin == TopicOrigin.REPORTED_IN_INTERVIEWS
            and candidate.n_sources >= 2
            and candidate.topic.key not in kept_keys
        ):
            kept.append(candidate)
            kept_keys.add(candidate.topic.key)
    state.candidates = kept
    await ctx.reporter.update("infer_topics", 80, f"Selected {len(kept)} topics from the taxonomy")
