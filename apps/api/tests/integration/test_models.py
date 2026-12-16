from __future__ import annotations

import uuid
from datetime import date

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import (
    Analysis,
    InterviewRecord,
    JobDescription,
    MapNode,
    MapNodeEvidence,
    ResearchRun,
    Resource,
    Resume,
    ResumeChunk,
    RevisionMap,
    Source,
    User,
)
from app.schemas.enums import (
    AnalysisStatus,
    LevelBand,
    PriorityBucket,
    RecordType,
    ResourceKind,
    ResourceOrigin,
    RoleFamily,
    RunStatus,
    TopicCategory,
    TopicOrigin,
)


def _vec() -> list[float]:
    return [0.01] * get_settings().embedding_dim


async def _seed_all(session: AsyncSession) -> dict[str, uuid.UUID]:
    user = User(email="a@example.com")
    session.add(user)
    await session.flush()

    resume = Resume(
        user_id=user.id,
        filename="cv.pdf",
        content_type="application/pdf",
        storage_key="resumes/x/cv.pdf",
        raw_text="resume text",
    )
    session.add(resume)
    await session.flush()

    chunk = ResumeChunk(
        resume_id=resume.id, section="skills", position=0, text="python", embedding=_vec()
    )
    session.add(chunk)

    jd = JobDescription(
        user_id=user.id,
        raw_text="jd text",
        company="Acme",
        company_norm="acme",
        role_title="Backend Engineer",
        role_family=RoleFamily.BACKEND,
        level_band=LevelBand.MID,
    )
    session.add(jd)

    run = ResearchRun(
        company_norm="acme",
        role_family=RoleFamily.BACKEND,
        level_band=LevelBand.MID,
        status=RunStatus.SUCCEEDED,
        stats={"queries": 1},
    )
    session.add(run)
    await session.flush()

    analysis = Analysis(
        user_id=user.id,
        resume_id=resume.id,
        jd_id=jd.id,
        status=AnalysisStatus.QUEUED,
        progress=0,
        research_run_id=run.id,
    )
    session.add(analysis)
    await session.flush()

    source = Source(
        url="https://example.com/a",
        domain="example.com",
        published_at=date(2026, 1, 1),
        content_hash="hash",
    )
    session.add(source)
    await session.flush()

    record = InterviewRecord(
        source_id=source.id,
        research_run_id=run.id,
        company_norm="acme",
        role_family=RoleFamily.BACKEND,
        level_band=LevelBand.MID,
        record_type=RecordType.QUESTION,
        text="Explain database indexing deeply",
        text_hash="abc",
        topic_keys=["dbms_sql"],
        evidence_snippet="Explain database indexing",
        reported_date=date(2026, 1, 1),
        confidence=0.9,
        embedding=_vec(),
    )
    session.add(record)
    await session.flush()

    rmap = RevisionMap(analysis_id=analysis.id, research_run_id=run.id, summary={"n": 1})
    session.add(rmap)
    await session.flush()

    node = MapNode(
        map_id=rmap.id,
        topic_key="dbms_sql",
        title="DBMS and SQL",
        category=TopicCategory.CS_FUNDAMENTALS,
        origin=TopicOrigin.REPORTED_IN_INTERVIEWS,
        priority=0.8,
        priority_bucket=PriorityBucket.HIGH,
        est_hours=3.0,
        personal_weight=0.5,
        confidence=0.7,
        evidence_count=1,
        position=0,
        resources=[],
        practice_questions=[],
    )
    session.add(node)
    await session.flush()

    session.add(MapNodeEvidence(node_id=node.id, record_id=record.id))

    resource = Resource(
        url="https://example.com/r",
        title="A resource",
        kind=ResourceKind.ARTICLE,
        topic_key="dbms_sql",
        origin=ResourceOrigin.CURATED,
    )
    session.add(resource)
    await session.commit()
    return {"user": user.id, "resume": resume.id, "chunk": chunk.id, "node": node.id}


async def test_round_trip_all_models(db_session: AsyncSession) -> None:
    ids = await _seed_all(db_session)
    for model in (User, Resume, ResumeChunk, JobDescription, Analysis, Source):
        count = await db_session.scalar(select(func.count()).select_from(model))
        assert count == 1
    assert await db_session.scalar(select(func.count()).select_from(InterviewRecord)) == 1
    assert await db_session.scalar(select(func.count()).select_from(ResearchRun)) == 1
    assert await db_session.scalar(select(func.count()).select_from(RevisionMap)) == 1
    assert await db_session.scalar(select(func.count()).select_from(MapNode)) == 1
    assert await db_session.scalar(select(func.count()).select_from(MapNodeEvidence)) == 1
    assert await db_session.scalar(select(func.count()).select_from(Resource)) == 1

    node = await db_session.get(MapNode, ids["node"])
    assert node is not None
    assert node.origin == TopicOrigin.REPORTED_IN_INTERVIEWS


async def test_deleting_resume_cascades_to_chunks(db_session: AsyncSession) -> None:
    ids = await _seed_all(db_session)
    resume = await db_session.get(Resume, ids["resume"])
    assert resume is not None
    await db_session.delete(resume)
    await db_session.commit()
    remaining = await db_session.scalar(select(func.count()).select_from(ResumeChunk))
    assert remaining == 0


async def test_unique_email_rejected(db_session: AsyncSession) -> None:
    db_session.add(User(email="dup@example.com"))
    await db_session.commit()
    db_session.add(User(email="dup@example.com"))
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


async def test_hnsw_and_gin_indexes_exist(db_session: AsyncSession) -> None:
    rows = await db_session.execute(
        text("SELECT indexdef FROM pg_indexes WHERE tablename = 'interview_records'")
    )
    defs = " ".join(r[0] for r in rows)
    assert "hnsw" in defs
    assert "gin" in defs


async def test_embedding_dimension_matches_settings(db_session: AsyncSession) -> None:
    typ = await db_session.scalar(
        text(
            "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
            "WHERE attrelid = 'interview_records'::regclass AND attname = 'embedding'"
        )
    )
    assert typ == f"vector({get_settings().embedding_dim})"
