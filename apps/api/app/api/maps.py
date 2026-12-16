from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_db_session
from app.core.errors import AppError
from app.db.models.analysis import Analysis
from app.db.models.revision_map import MapNode, RevisionMap
from app.db.models.user import User
from app.schemas.api import MapNodeOut, MapNodePatch, MapOut

router = APIRouter(tags=["maps"])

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


def _node_out(node: MapNode, children: list[MapNodeOut]) -> MapNodeOut:
    draft = node.draft or {}
    return MapNodeOut(
        id=node.id,
        topic_key=node.topic_key,
        title=node.title,
        category=node.category,
        origin=node.origin,
        priority=node.priority,
        priority_bucket=node.priority_bucket,
        est_hours=node.est_hours,
        personal_weight=node.personal_weight,
        confidence=node.confidence,
        evidence_count=node.evidence_count,
        rationale=str(draft.get("rationale", "")),
        study_tip=str(draft.get("study_tip", "")),
        resources=node.resources,
        practice_questions=node.practice_questions,
        notes=node.notes,
        done=node.done,
        in_jd=node.in_jd,
        children=children,
    )


def _build_tree(nodes: list[MapNode]) -> list[MapNodeOut]:
    by_parent: dict[uuid.UUID | None, list[MapNode]] = {}
    for node in nodes:
        by_parent.setdefault(node.parent_id, []).append(node)

    def build(node: MapNode) -> MapNodeOut:
        children = [
            build(child)
            for child in sorted(
                by_parent.get(node.id, []), key=lambda item: (-item.priority, item.position)
            )
        ]
        return _node_out(node, children)

    roots = [
        build(node)
        for node in sorted(
            by_parent.get(None, []),
            key=lambda item: (
                CATEGORY_ORDER.index(item.category.value),
                -item.priority,
                item.position,
            ),
        )
    ]
    return roots


async def _owned_map(session: AsyncSession, user: User, map_id: uuid.UUID) -> RevisionMap:
    revision = await session.scalar(
        select(RevisionMap)
        .join(Analysis, Analysis.id == RevisionMap.analysis_id)
        .where(RevisionMap.id == map_id, Analysis.user_id == user.id)
    )
    if revision is None:
        raise AppError("not_found", "Map not found.", 404)
    return revision


@router.get("/maps/{map_id}", response_model=MapOut)
async def get_map(
    map_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> MapOut:
    revision = await _owned_map(session, user, map_id)
    nodes = list(
        (await session.scalars(select(MapNode).where(MapNode.map_id == revision.id))).all()
    )
    summary: dict[str, Any] = dict(revision.summary or {})
    return MapOut(
        id=revision.id,
        analysis_id=revision.analysis_id,
        overview=str(summary.get("overview", "")),
        summary=summary,
        nodes=_build_tree(nodes),
    )


@router.patch("/map-nodes/{node_id}", response_model=MapNodeOut)
async def patch_node(
    node_id: uuid.UUID,
    body: MapNodePatch,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> MapNodeOut:
    node = await session.scalar(
        select(MapNode)
        .join(RevisionMap, RevisionMap.id == MapNode.map_id)
        .join(Analysis, Analysis.id == RevisionMap.analysis_id)
        .where(MapNode.id == node_id, Analysis.user_id == user.id)
    )
    if node is None:
        raise AppError("not_found", "Map node not found.", 404)
    if body.done is not None:
        node.done = body.done
    if body.notes is not None:
        node.notes = body.notes
    await session.commit()
    await session.refresh(node)
    return _node_out(node, [])
