from __future__ import annotations

from collections.abc import AsyncGenerator
from pathlib import Path

import httpx
import pytest

from app.api import analyses as analyses_api
from app.core.config import get_settings
from app.main import create_app
from app.providers.llm.fake import FakeLLM
from app.providers.llm.fake_data import SAMPLE_JD_TEXT
from app.worker.tasks import run_analysis
from tests.pipeline_helpers import (
    CountingEmbeddingProvider,
    CountingSearchProvider,
    create_analysis,
    fixture_files,
    make_runtime,
    upload_resume,
)


@pytest.fixture
async def e2e_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncGenerator[httpx.AsyncClient]:
    monkeypatch.setattr(get_settings(), "storage_local_dir", str(tmp_path / "uploads"))

    async def fake_enqueue(_analysis_id: object, _force: bool) -> None:
        return None

    monkeypatch.setattr(analyses_api, "enqueue_analysis", fake_enqueue)
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


async def test_full_pipeline_fake_providers_and_cache(
    e2e_client: httpx.AsyncClient, tmp_path: Path
) -> None:
    files = fixture_files(tmp_path)
    resume = await upload_resume(e2e_client, files["pdf"])
    llm = FakeLLM()
    runtime = make_runtime(storage_dir=tmp_path / "runtime", llm=llm)
    embedder = CountingEmbeddingProvider(runtime["embedder"])
    runtime["embedder"] = embedder
    search: CountingSearchProvider = runtime["search"]

    first_id = await create_analysis(e2e_client, resume["id"], jd_text=SAMPLE_JD_TEXT)
    await run_analysis(runtime, str(first_id))

    analysis = (await e2e_client.get(f"/v1/analyses/{first_id}")).json()
    assert analysis["status"] == "succeeded", analysis
    assert len(embedder.batch_sizes) <= 10
    assert max(embedder.batch_sizes) <= get_settings().embedding_batch_size
    assert 1 not in embedder.batch_sizes
    assert analysis["gap_analysis"] is not None
    map_body = (await e2e_client.get(f"/v1/maps/{analysis['map_id']}")).json()
    nodes = map_body["nodes"]
    assert nodes
    reported = [
        node
        for node in nodes
        if node["origin"] == "reported_in_interviews" and node["evidence_count"] > 0
    ]
    assert reported
    questions = [question for node in reported for question in node["practice_questions"]]
    assert questions
    assert all("interviews.example.org" in q["source_url"] for q in questions)
    assert search.search_calls > 0
    first_search_calls = search.search_calls
    first_fetch_calls = search.fetch_calls

    for _role, system, user in llm.calls:
        combined = system + user
        assert "jordan.rivera@example.com" not in combined
        assert "555-0100" not in combined

    second_id = await create_analysis(e2e_client, resume["id"], jd_text=SAMPLE_JD_TEXT)
    await run_analysis(runtime, str(second_id))
    second = (await e2e_client.get(f"/v1/analyses/{second_id}")).json()
    assert second["status"] == "succeeded", second
    assert search.search_calls == first_search_calls
    assert search.fetch_calls == first_fetch_calls

    third_id = await create_analysis(
        e2e_client, resume["id"], jd_text=SAMPLE_JD_TEXT, force_refresh=True
    )
    await run_analysis(runtime, str(third_id), force_refresh=True)
    third = (await e2e_client.get(f"/v1/analyses/{third_id}")).json()
    assert third["status"] == "succeeded", third
    assert search.search_calls > first_search_calls
