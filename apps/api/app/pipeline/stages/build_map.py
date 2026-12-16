from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import select

from app.db.models.interview_record import InterviewRecord
from app.db.models.revision_map import MapNode, MapNodeEvidence, RevisionMap
from app.db.models.source import Source
from app.pipeline.context import PipelineContext, PipelineState, TopicCandidate
from app.pipeline.prompts import load_prompt
from app.schemas.revision_map import MapDraft
from app.services.urls import domain_of

CATEGORY_ORDER = [
    "cs_fundamentals",
    "dsa",
    "system_design",
    "low_level_design",
    "modern_ai",
    "company_specific",
    "role_specific",
    "behavioral",
]


def _gap_label(gap: float) -> str:
    if gap <= 0.34:
        return "strong"
    if gap <= 0.66:
        return "partial"
    return "none"


def _latest_per_cluster(records: list[InterviewRecord]) -> list[InterviewRecord]:
    best: dict[uuid.UUID | None, InterviewRecord] = {}
    for record in records:
        key = record.cluster_id
        current = best.get(key)
        if current is None:
            best[key] = record
            continue
        stamp = record.reported_date.toordinal() if record.reported_date else 0
        current_stamp = current.reported_date.toordinal() if current.reported_date else 0
        if stamp > current_stamp:
            best[key] = record
    return list(best.values())


def _rationale(candidate: TopicCandidate) -> str:
    if candidate.in_jd:
        return "Included because it is in the job description."
    if candidate.n_sources > 0:
        return f"Included because {candidate.n_sources} sources reported it."
    return "Included because it is typical for this role."


async def run_build_map(ctx: PipelineContext, state: PipelineState) -> None:
    if state.parsed_jd is None:
        raise LookupError("job description was not parsed")
    candidate_by_key = {candidate.topic.key: candidate for candidate in state.candidates}
    evidence_ids = {item.record.id for candidate in state.candidates for item in candidate.evidence}
    records, sources = await _load_records(ctx, evidence_ids)

    payload = {
        "jd_summary": state.parsed_jd.model_dump(mode="json"),
        "resume_skills": state.parsed_resume.skills if state.parsed_resume else [],
        "candidates": [
            {
                "topic_key": candidate.topic.key,
                "name": candidate.topic.name,
                "category": candidate.topic.category.value,
                "bucket": candidate.bucket.value,
                "in_jd": candidate.in_jd,
                "origin": candidate.origin.value,
                "gap": _gap_label(candidate.gap),
                "evidence": [
                    {
                        "id": str(record.id),
                        "text": record.text,
                        "round_type": record.round_type.value if record.round_type else None,
                        "reported_date": record.reported_date.isoformat()
                        if record.reported_date
                        else None,
                        "source_domain": domain_of(sources.get(record.source_id, "")),
                    }
                    for record in _evidence_for_payload(candidate)
                ],
            }
            for candidate in state.candidates
        ],
    }
    result = await ctx.llm.complete_structured(
        role="synthesis",
        system=load_prompt("build_map"),
        user=load_prompt("build_map") + "\nPAYLOAD_JSON:\n" + json.dumps(payload),
        schema=MapDraft,
    )
    draft_nodes: dict[str, Any] = {}
    for draft_node in result.parsed.nodes:
        if draft_node.topic_key in candidate_by_key and draft_node.topic_key not in draft_nodes:
            draft_nodes[draft_node.topic_key] = draft_node

    ordered = sorted(
        state.candidates,
        key=lambda candidate: (
            CATEGORY_ORDER.index(candidate.topic.category.value),
            -candidate.priority,
        ),
    )

    async with ctx.sessionmaker() as session:
        revision = RevisionMap(
            analysis_id=ctx.analysis_id,
            research_run_id=state.research_run_id,
            summary={"overview": result.parsed.overview},
        )
        session.add(revision)
        await session.flush()

        node_rows: list[MapNode] = []
        by_topic: dict[str, MapNode] = {}
        for position, candidate in enumerate(ordered):
            draft = draft_nodes.get(candidate.topic.key)
            rationale = draft.rationale if draft else _rationale(candidate)
            study_tip = draft.study_tip if draft else ""
            practice = _practice_questions(
                draft.practice_record_ids if draft else [],
                candidate,
                records,
                sources,
            )
            resource_items = [
                entry.model_dump(mode="json")
                for entry in ctx.resources.get(candidate.topic.key, [])[:3]
            ]
            parent = by_topic.get(candidate.topic.parent) if candidate.topic.parent else None
            node = MapNode(
                map_id=revision.id,
                parent_id=parent.id if parent else None,
                topic_key=candidate.topic.key,
                title=draft.title if draft else candidate.topic.name,
                category=candidate.topic.category,
                origin=candidate.origin,
                priority=candidate.priority,
                priority_bucket=candidate.bucket,
                est_hours=candidate.est_hours,
                personal_weight=candidate.gap,
                confidence=candidate.confidence,
                evidence_count=candidate.n_sources,
                position=position,
                resources=resource_items,
                practice_questions=practice,
                draft={"rationale": rationale, "study_tip": study_tip},
            )
            session.add(node)
            node_rows.append(node)
            by_topic[candidate.topic.key] = node
        await session.flush()

        for node, candidate in zip(node_rows, ordered, strict=True):
            seen: set[uuid.UUID] = set()
            for item in candidate.evidence:
                if item.record.id in seen:
                    continue
                seen.add(item.record.id)
                session.add(MapNodeEvidence(node_id=node.id, record_id=item.record.id))
        await session.commit()
        state.map_id = revision.id

    await ctx.reporter.update("build_map", 92, "Built the revision map")


def _evidence_for_payload(candidate: TopicCandidate) -> list[InterviewRecord]:
    records = _latest_per_cluster([item.record for item in candidate.evidence])
    records.sort(key=lambda record: record.text)
    return records[:8]


def _practice_questions(
    ids: list[uuid.UUID],
    candidate: TopicCandidate,
    records: dict[uuid.UUID, InterviewRecord],
    sources: dict[uuid.UUID, str],
) -> list[dict[str, Any]]:
    allowed = {item.record.id for item in candidate.evidence}
    chosen = [
        records[record_id] for record_id in ids if record_id in allowed and record_id in records
    ]
    result: list[dict[str, Any]] = []
    for record in _latest_per_cluster(chosen):
        result.append(
            {
                "evidence_id": str(record.id),
                "text": record.text,
                "source_url": sources.get(record.source_id, ""),
                "reported_date": record.reported_date.isoformat() if record.reported_date else None,
            }
        )
    return result


async def _load_records(
    ctx: PipelineContext, ids: set[uuid.UUID]
) -> tuple[dict[uuid.UUID, InterviewRecord], dict[uuid.UUID, str]]:
    if not ids:
        return {}, {}
    async with ctx.sessionmaker() as session:
        records = {
            record.id: record
            for record in (
                await session.scalars(select(InterviewRecord).where(InterviewRecord.id.in_(ids)))
            ).all()
        }
        source_ids = {record.source_id for record in records.values()}
        sources = {
            source.id: source.url
            for source in (
                await session.scalars(select(Source).where(Source.id.in_(source_ids)))
            ).all()
        }
        return records, sources
