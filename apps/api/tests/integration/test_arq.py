from __future__ import annotations

import uuid

from arq.connections import RedisSettings, create_pool
from arq.worker import create_worker

from app.api.analyses import enqueue_analysis
from app.core.config import get_settings
from app.db.models.analysis import Analysis
from app.db.models.job_description import JobDescription
from app.db.models.resume import Resume
from app.db.models.user import User
from app.db.session import get_sessionmaker
from app.providers.llm.fake_data import SAMPLE_JD_TEXT, SAMPLE_RESUME_TEXT
from app.schemas.enums import AnalysisStatus, LevelBand, RoleFamily
from app.worker.settings import WorkerSettings


async def test_worker_burst_processes_queued_analysis() -> None:
    settings = get_settings()
    pool = await create_pool(RedisSettings.from_dsn(settings.redis_url))
    await pool.flushdb()
    await pool.aclose()

    db = get_sessionmaker()
    async with db() as session:
        user = User(email=f"{uuid.uuid4()}@example.com")
        session.add(user)
        await session.flush()
        resume = Resume(
            user_id=user.id,
            filename="resume.pdf",
            content_type="application/pdf",
            storage_key="resumes/test.pdf",
            raw_text=SAMPLE_RESUME_TEXT,
        )
        jd = JobDescription(
            user_id=user.id,
            raw_text=SAMPLE_JD_TEXT,
            company="Acme Robotics",
            company_norm="acme robotics",
            role_title="Senior Backend Engineer",
            role_family=RoleFamily.GENERIC_SWE,
            level_band=LevelBand.UNKNOWN,
        )
        session.add_all([resume, jd])
        await session.flush()
        analysis = Analysis(
            user_id=user.id,
            resume_id=resume.id,
            jd_id=jd.id,
            status=AnalysisStatus.QUEUED,
        )
        session.add(analysis)
        await session.commit()
        analysis_id = analysis.id

    await enqueue_analysis(analysis_id, False)
    worker = create_worker(WorkerSettings, burst=True, poll_delay=0.05)
    await worker.async_run()

    async with db() as session:
        finished = await session.get(Analysis, analysis_id)
        assert finished is not None
        assert finished.status == AnalysisStatus.SUCCEEDED
        assert finished.progress == 100
        assert finished.error is None
        assert finished.gap_analysis is not None
