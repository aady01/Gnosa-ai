from __future__ import annotations

import uuid
from collections.abc import AsyncGenerator
from pathlib import Path

import httpx
import pytest
from sqlalchemy import func, select

from app.api import analyses as analyses_api
from app.core.config import get_settings
from app.db.models.analysis import Analysis
from app.db.models.resume import Resume, ResumeChunk
from app.db.session import get_sessionmaker
from app.main import create_app
from app.providers.llm.fake_data import SAMPLE_JD_TEXT
from app.worker.tasks import run_analysis
from tests.pipeline_helpers import (
    create_analysis,
    fixture_files,
    make_runtime,
    upload_resume,
)


@pytest.fixture
def upload_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "uploads"
    monkeypatch.setattr(get_settings(), "storage_local_dir", str(directory))
    return directory


@pytest.fixture
async def api_client(
    upload_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncGenerator[httpx.AsyncClient]:
    async def fake_enqueue(_analysis_id: object, _force: bool) -> None:
        return None

    monkeypatch.setattr(analyses_api, "enqueue_analysis", fake_enqueue)
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


async def test_upload_and_delete_resume(
    api_client: httpx.AsyncClient, tmp_path: Path, upload_dir: Path
) -> None:
    files = fixture_files(tmp_path)
    body = await upload_resume(api_client, files["pdf"])
    resume_id = body["id"]

    db = get_sessionmaker()
    async with db() as session:
        assert await session.get(Resume, uuid.UUID(resume_id)) is not None
        stored = list((upload_dir / "resumes").rglob("*.pdf"))
        assert stored

    deleted = await api_client.delete(f"/v1/resumes/{resume_id}")
    assert deleted.status_code == 204
    async with db() as session:
        assert await session.get(Resume, uuid.UUID(resume_id)) is None
        assert not stored[0].exists()


async def test_upload_rejects_wrong_type_and_oversize(
    api_client: httpx.AsyncClient,
) -> None:
    bad_type = await api_client.post(
        "/v1/resumes", files={"file": ("resume.txt", b"hello", "text/plain")}
    )
    assert bad_type.status_code == 415
    assert bad_type.json()["error"]["code"] == "unsupported_file_type"

    huge = b"%PDF-" + b"0" * (5 * 1024 * 1024)
    too_big = await api_client.post(
        "/v1/resumes", files={"file": ("resume.pdf", huge, "application/pdf")}
    )
    assert too_big.status_code == 413
    assert too_big.json()["error"]["code"] == "file_too_large"

    unparseable = await api_client.post(
        "/v1/resumes",
        files={"file": ("resume.pdf", b"%PDF-1.4 garbage", "application/pdf")},
    )
    assert unparseable.status_code == 422
    assert unparseable.json()["error"]["code"] == "unparseable_resume"


async def test_analysis_flow_map_patch_and_events(
    api_client: httpx.AsyncClient, tmp_path: Path
) -> None:
    files = fixture_files(tmp_path)
    resume = await upload_resume(api_client, files["pdf"])
    analysis_id = await create_analysis(api_client, resume["id"], jd_text=SAMPLE_JD_TEXT)

    queued = await api_client.get(f"/v1/analyses/{analysis_id}")
    assert queued.status_code == 200
    assert queued.json()["status"] == "queued"
    assert queued.json()["map_id"] is None

    runtime = make_runtime(storage_dir=tmp_path / "runtime-uploads")
    await run_analysis(runtime, str(analysis_id))

    done = await api_client.get(f"/v1/analyses/{analysis_id}")
    body = done.json()
    assert body["status"] == "succeeded"
    assert body["progress"] == 100
    assert body["gap_analysis"]["overall_fit"] == "moderate"
    map_id = body["map_id"]
    assert map_id

    map_response = await api_client.get(f"/v1/maps/{map_id}")
    assert map_response.status_code == 200
    map_body = map_response.json()
    assert map_body["overview"]
    assert map_body["nodes"]
    first = map_body["nodes"][0]
    node_id = first["id"]

    patched = await api_client.patch(
        f"/v1/map-nodes/{node_id}", json={"done": True, "notes": "focus here"}
    )
    assert patched.status_code == 200
    assert patched.json()["done"] is True
    assert patched.json()["notes"] == "focus here"

    refetched = await api_client.get(f"/v1/maps/{map_id}")
    node = next(n for n in refetched.json()["nodes"] if n["id"] == node_id)
    assert node["done"] is True

    events = await api_client.get(f"/v1/analyses/{analysis_id}/events")
    assert events.status_code == 200
    assert "event: progress" in events.text
    assert '"status":"succeeded"' in events.text

    db = get_sessionmaker()
    async with db() as session:
        assert (
            await session.scalar(
                select(func.count())
                .select_from(ResumeChunk)
                .where(ResumeChunk.resume_id == uuid.UUID(resume["id"]))
            )
            == 4
        )
    await api_client.delete(f"/v1/resumes/{resume['id']}")
    async with db() as session:
        assert (
            await session.scalar(
                select(func.count()).select_from(Analysis).where(Analysis.id == analysis_id)
            )
            == 0
        )
        assert (
            await session.scalar(
                select(func.count())
                .select_from(ResumeChunk)
                .where(ResumeChunk.resume_id == uuid.UUID(resume["id"]))
            )
            == 0
        )


async def test_create_analysis_queue_failure(
    api_client: httpx.AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = fixture_files(tmp_path)
    resume = await upload_resume(api_client, files["pdf"])

    async def boom(_analysis_id: object, _force: bool) -> None:
        raise RuntimeError("redis down")

    monkeypatch.setattr(analyses_api, "enqueue_analysis", boom)
    response = await api_client.post(
        "/v1/analyses",
        json={
            "resume_id": resume["id"],
            "company": "Acme Robotics",
            "role_title": "Senior Backend Engineer",
            "jd_text": SAMPLE_JD_TEXT,
        },
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "queue_unavailable"


async def test_re_research_creates_new_analysis(
    api_client: httpx.AsyncClient, tmp_path: Path
) -> None:
    files = fixture_files(tmp_path)
    resume = await upload_resume(api_client, files["pdf"])
    analysis_id = await create_analysis(api_client, resume["id"], jd_text=SAMPLE_JD_TEXT)
    response = await api_client.post(f"/v1/analyses/{analysis_id}/re-research")
    assert response.status_code == 202
    assert response.json()["id"] != str(analysis_id)


async def test_other_users_rows_are_404(api_client: httpx.AsyncClient, tmp_path: Path) -> None:
    files = fixture_files(tmp_path)
    resume = await upload_resume(api_client, files["pdf"])
    analysis_id = await create_analysis(api_client, resume["id"], jd_text=SAMPLE_JD_TEXT)
    missing = uuid.uuid4()
    assert (await api_client.get(f"/v1/analyses/{missing}")).status_code == 404
    assert (await api_client.get(f"/v1/maps/{missing}")).status_code == 404
    assert (await api_client.delete(f"/v1/resumes/{missing}")).status_code == 404
    assert (
        await api_client.patch(f"/v1/map-nodes/{missing}", json={"done": True})
    ).status_code == 404
    assert analysis_id is not None


async def test_validation_errors_use_envelope(api_client: httpx.AsyncClient) -> None:
    response = await api_client.post("/v1/analyses", json={"company": "Acme"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"
