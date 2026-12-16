from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models.analysis import Analysis
from app.db.models.job_description import JobDescription
from app.db.models.resource import Resource
from app.db.models.resume import Resume
from app.db.models.revision_map import MapNode, RevisionMap
from app.db.models.user import User
from app.db.session import get_sessionmaker
from app.pipeline.context import PipelineState
from app.pipeline.stages import verify as verify_stage
from app.pipeline.stages.verify import run_verify
from app.providers.llm.fake_data import SAMPLE_JD_TEXT, SAMPLE_RESUME_TEXT
from app.schemas.enums import (
    AnalysisStatus,
    LevelBand,
    PriorityBucket,
    ResourceOrigin,
    RoleFamily,
    TopicCategory,
    TopicOrigin,
)
from app.services.link_validator import LinkStatus


class Reporter:
    def __init__(self) -> None:
        self.updates: list[tuple[str, int, str]] = []

    async def update(self, stage: str, progress: int, message: str) -> None:
        self.updates.append((stage, progress, message))


def _node(
    map_id: uuid.UUID,
    topic_key: str,
    *,
    origin: TopicOrigin,
    evidence_count: int,
    resources: list[dict[str, Any]],
    questions: list[dict[str, Any]],
    position: int,
    category: TopicCategory = TopicCategory.SYSTEM_DESIGN,
) -> MapNode:
    return MapNode(
        map_id=map_id,
        topic_key=topic_key,
        title=topic_key,
        category=category,
        origin=origin,
        priority=0.5,
        priority_bucket=PriorityBucket.MEDIUM,
        est_hours=2.0,
        personal_weight=0.5,
        confidence=0.5,
        evidence_count=evidence_count,
        position=position,
        resources=resources,
        practice_questions=questions,
        draft={},
    )


async def test_verify_invariants_and_summary(db_session: AsyncSession, monkeypatch: Any) -> None:
    now = datetime(2026, 1, 15, tzinfo=UTC)
    user = User(email=f"{uuid.uuid4()}@example.com")
    db_session.add(user)
    await db_session.flush()
    resume = Resume(
        user_id=user.id,
        filename="resume.pdf",
        content_type="application/pdf",
        storage_key="k",
        raw_text=SAMPLE_RESUME_TEXT,
    )
    jd = JobDescription(
        user_id=user.id,
        raw_text=SAMPLE_JD_TEXT,
        company="Acme Robotics",
        company_norm="acme robotics",
        role_title="Senior Backend Engineer",
        role_family=RoleFamily.BACKEND,
        level_band=LevelBand.SENIOR,
    )
    db_session.add_all([resume, jd])
    await db_session.flush()
    analysis = Analysis(
        user_id=user.id,
        resume_id=resume.id,
        jd_id=jd.id,
        status=AnalysisStatus.RUNNING,
    )
    db_session.add(analysis)
    await db_session.flush()
    revision = RevisionMap(analysis_id=analysis.id, summary={"overview": "x"})
    db_session.add(revision)
    await db_session.flush()

    dangling_id = uuid.uuid4()
    good_url = "https://good.example.org/guide"
    bad_url = "https://bad.example.org/guide"
    reported = _node(
        revision.id,
        "system_design",
        origin=TopicOrigin.REPORTED_IN_INTERVIEWS,
        evidence_count=3,
        resources=[
            {"url": good_url, "title": "Good", "kind": "article"},
            {"url": bad_url, "title": "Bad", "kind": "article"},
        ],
        questions=[
            {
                "question": "Dangling?",
                "evidence_id": str(dangling_id),
                "source_url": "https://interviews.example.org/a",
            },
            {"question": "No source?", "evidence_id": str(uuid.uuid4())},
        ],
        position=0,
    )
    in_jd = _node(
        revision.id,
        "databases",
        origin=TopicOrigin.IN_JD,
        evidence_count=0,
        resources=[],
        questions=[],
        position=1,
        category=TopicCategory.ROLE_SPECIFIC,
    )
    in_jd.in_jd = True
    db_session.add_all([reported, in_jd])
    await db_session.commit()

    async def fake_validate(urls: list[str]) -> dict[str, LinkStatus]:
        return {
            url: LinkStatus(
                ok=url == good_url,
                status_code=200 if url == good_url else 404,
            )
            for url in urls
        }

    monkeypatch.setattr(verify_stage, "validate", fake_validate)

    reporter = Reporter()
    ctx = SimpleNamespace(
        sessionmaker=get_sessionmaker(),
        settings=get_settings(),
        now=lambda: now,
        analysis_id=analysis.id,
        reporter=reporter,
    )
    state = PipelineState(
        user_id=user.id,
        resume_id=resume.id,
        jd_id=jd.id,
        untagged_records=2,
    )
    await run_verify(ctx, state)  # type: ignore[arg-type]

    async with get_sessionmaker()() as session:
        nodes = {n.topic_key: n for n in (await session.scalars(select(MapNode))).all()}
        assert nodes["system_design"].origin == TopicOrigin.INFERRED_FROM_ROLE
        assert nodes["system_design"].evidence_count == 0
        assert nodes["system_design"].practice_questions == []
        assert [r["url"] for r in nodes["system_design"].resources] == [good_url]
        assert nodes["databases"].origin == TopicOrigin.IN_JD

        stored = (await session.scalars(select(Resource))).all()
        by_url = {r.url: r for r in stored}
        assert by_url[good_url].ok is True
        assert by_url[bad_url].ok is False
        assert by_url[good_url].origin == ResourceOrigin.CURATED

        refreshed = await session.get(RevisionMap, revision.id)
        assert refreshed is not None
        summary = refreshed.summary
        assert summary["overview"] == "x"
        assert summary["counts_by_category"] == {"system_design": 1, "role_specific": 1}
        assert summary["counts_by_origin"] == {"inferred_from_role": 1, "in_jd": 1}
        assert summary["untagged_records"] == 2
        assert summary["unknown_date_share"] == 0.0
        assert summary["warnings"] == [
            "no recent evidence found, showing role-based topics only",
            "1 resources removed",
            "2 practice questions removed",
        ]

    assert reporter.updates == [("verify", 100, "Verified the map")]
