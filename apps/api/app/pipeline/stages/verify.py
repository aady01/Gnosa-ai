from __future__ import annotations

import uuid
from collections import Counter
from datetime import timedelta
from typing import Any

from sqlalchemy import select

from app.db.models.analysis import Analysis
from app.db.models.interview_record import InterviewRecord
from app.db.models.resource import Resource
from app.db.models.revision_map import MapNode, MapNodeEvidence, RevisionMap
from app.pipeline.context import PipelineContext, PipelineState
from app.schemas.enums import ResourceOrigin, TopicOrigin
from app.schemas.resume import GapAnalysis
from app.services.link_validator import validate


def _normalize(value: str) -> str:
    return " ".join(value.split())


async def _check_resources(
    ctx: PipelineContext, nodes: list[MapNode]
) -> tuple[dict[str, bool], int]:
    wanted: dict[str, dict[str, Any]] = {}
    for node in nodes:
        for item in node.resources:
            wanted.setdefault(item["url"], item)

    results: dict[str, bool] = {}
    async with ctx.sessionmaker() as session:
        existing = (
            {
                resource.url: resource
                for resource in (
                    await session.scalars(select(Resource).where(Resource.url.in_(wanted)))
                ).all()
            }
            if wanted
            else {}
        )
        for url, resource in existing.items():
            fresh = (
                resource.last_checked_at is not None
                and ctx.now() - resource.last_checked_at
                < timedelta(days=ctx.settings.link_recheck_days)
                and resource.ok is not None
            )
            if fresh:
                results[url] = bool(resource.ok)
        to_check = [url for url in wanted if url not in results]
    if to_check:
        statuses = await validate(to_check)
        async with ctx.sessionmaker() as session:
            for url in to_check:
                status = statuses.get(url)
                ok = bool(status.ok) if status else False
                code = status.status_code if status else None
                results[url] = ok
                target: Resource | None = existing.get(url)
                if target is None:
                    item = wanted[url]
                    target = Resource(
                        url=url,
                        title=item.get("title", url),
                        kind=item.get("kind", "article"),
                        topic_key=None,
                        origin=ResourceOrigin.CURATED,
                    )
                    session.add(target)
                target.last_checked_at = ctx.now()
                target.ok = ok
                target.status_code = code
            await session.commit()
    removed = sum(1 for ok in results.values() if not ok)
    return results, removed


async def run_verify(ctx: PipelineContext, state: PipelineState) -> None:
    removed_questions = 0
    removed_resources = 0
    async with ctx.sessionmaker() as session:
        revision = await session.scalar(
            select(RevisionMap).where(RevisionMap.analysis_id == ctx.analysis_id)
        )
        if revision is None:
            raise LookupError("revision map was not built")
        nodes = list(
            (await session.scalars(select(MapNode).where(MapNode.map_id == revision.id))).all()
        )
        links: dict[uuid.UUID, set[uuid.UUID]] = {}
        for node_id, record_id in (
            await session.execute(
                select(MapNodeEvidence.node_id, MapNodeEvidence.record_id)
                .join(MapNode, MapNode.id == MapNodeEvidence.node_id)
                .where(MapNode.map_id == revision.id)
            )
        ).all():
            links.setdefault(node_id, set()).add(record_id)

        valid_records = {
            record.id: record
            for record in (
                await session.scalars(
                    select(InterviewRecord).where(
                        InterviewRecord.id.in_(
                            {record_id for ids in links.values() for record_id in ids}
                        )
                    )
                )
            ).all()
        }

        for node in nodes:
            kept: list[dict[str, Any]] = []
            for question in node.practice_questions:
                evidence_id = uuid.UUID(str(question["evidence_id"]))
                if evidence_id in links.get(node.id, set()) and question.get("source_url"):
                    kept.append(question)
                else:
                    removed_questions += 1
            node.practice_questions = kept
            if node.origin == TopicOrigin.REPORTED_IN_INTERVIEWS and not links.get(node.id):
                node.origin = TopicOrigin.IN_JD if node.in_jd else TopicOrigin.INFERRED_FROM_ROLE
                node.evidence_count = 0

        resource_ok, removed_resources = await _check_resources(ctx, nodes)
        for node in nodes:
            kept_resources = [
                item for item in node.resources if resource_ok.get(item["url"], False)
            ]
            node.resources = kept_resources
        await session.commit()

        summary: dict[str, Any] = dict(revision.summary or {})
        summary["counts_by_category"] = dict(Counter(node.category.value for node in nodes))
        summary["counts_by_origin"] = dict(Counter(node.origin.value for node in nodes))
        summary["untagged_records"] = state.untagged_records
        evidence_records = [
            valid_records[rid] for ids in links.values() for rid in ids if rid in valid_records
        ]
        unknown = sum(1 for record in evidence_records if record.reported_date is None)
        summary["unknown_date_share"] = (
            round(unknown / len(evidence_records), 3) if evidence_records else 0.0
        )
        warnings: list[str] = []
        if not any(node.origin == TopicOrigin.REPORTED_IN_INTERVIEWS for node in nodes):
            warnings.append("no recent evidence found, showing role-based topics only")
        if removed_resources:
            warnings.append(f"{removed_resources} resources removed")
        if removed_questions:
            warnings.append(f"{removed_questions} practice questions removed")
        summary["warnings"] = warnings
        revision.summary = summary

        if state.gap_analysis is not None:
            analysis = await session.get(Analysis, ctx.analysis_id)
            if analysis is not None:
                cleaned = _clean_gap(state.gap_analysis, state.resume_text)
                analysis.gap_analysis = cleaned.model_dump(mode="json")
        await session.commit()

    await ctx.reporter.update("verify", 100, "Verified the map")


def _clean_gap(gap: GapAnalysis, resume_text: str) -> GapAnalysis:
    normalized = _normalize(resume_text)
    data = gap.model_dump(mode="json")
    suggestions: list[dict[str, Any]] = []
    for suggestion in data["bullet_suggestions"]:
        if _normalize(str(suggestion["original"])) in normalized:
            suggestions.append(suggestion)
    data["bullet_suggestions"] = suggestions
    for skill in data["skills"]:
        evidence = skill.get("resume_evidence")
        if evidence and _normalize(str(evidence)) not in normalized:
            skill["resume_evidence"] = None
    return GapAnalysis.model_validate(data)
