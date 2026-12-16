from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any

from app.core.errors import UserFacingError
from app.pipeline import runner
from app.pipeline.context import PipelineState
from app.schemas.enums import AnalysisStatus


@dataclass
class FakeReporter:
    updates: list[tuple[str, int, str]] = field(default_factory=list)

    async def update(self, stage: str, progress: int, message: str) -> None:
        self.updates.append((stage, progress, message))


def _state() -> PipelineState:
    return PipelineState(user_id=uuid.uuid4(), resume_id=uuid.uuid4(), jd_id=uuid.uuid4())


async def test_runner_marks_failed_on_stage_exception(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    finished: list[tuple[AnalysisStatus, str | None]] = []
    reporter = FakeReporter()

    async def load_state(_ctx: Any) -> PipelineState:
        return _state()

    async def ok(_ctx: Any, _state: PipelineState) -> None:
        return None

    async def boom(_ctx: Any, _state: PipelineState) -> None:
        raise ValueError("hidden detail")

    async def set_running(_ctx: Any) -> None:
        return None

    async def set_finished(_ctx: Any, status: AnalysisStatus, error: str | None) -> None:
        finished.append((status, error))

    monkeypatch.setattr(runner, "load_state", load_state)
    monkeypatch.setattr(runner, "_set_running", set_running)
    monkeypatch.setattr(runner, "_set_finished", set_finished)
    monkeypatch.setattr(
        runner,
        "STAGES",
        (
            ("parse_inputs", 0, 15, ok),
            ("gap_analysis", 15, 30, boom),
            ("research", 30, 70, ok),
        ),
    )
    ctx = SimpleNamespace(reporter=reporter, analysis_id=uuid.uuid4())
    await runner.run_pipeline(ctx)  # type: ignore[arg-type]

    assert finished == [(AnalysisStatus.FAILED, "gap_analysis failed: ValueError")]
    assert reporter.updates[-1][0] == "gap_analysis"
    assert "failed: ValueError" in reporter.updates[-1][2]


async def test_runner_uses_user_facing_message(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    finished: list[tuple[AnalysisStatus, str | None]] = []
    reporter = FakeReporter()

    async def load_state(_ctx: Any) -> PipelineState:
        return _state()

    async def boom(_ctx: Any, _state: PipelineState) -> None:
        raise UserFacingError("invalid_request", "The job description URL failed.", 422)

    async def set_running(_ctx: Any) -> None:
        return None

    async def set_finished(_ctx: Any, status: AnalysisStatus, error: str | None) -> None:
        finished.append((status, error))

    monkeypatch.setattr(runner, "load_state", load_state)
    monkeypatch.setattr(runner, "_set_running", set_running)
    monkeypatch.setattr(runner, "_set_finished", set_finished)
    monkeypatch.setattr(runner, "STAGES", (("parse_inputs", 0, 15, boom),))
    ctx = SimpleNamespace(reporter=reporter, analysis_id=uuid.uuid4())
    await runner.run_pipeline(ctx)  # type: ignore[arg-type]

    assert finished == [(AnalysisStatus.FAILED, "The job description URL failed.")]


async def test_runner_marks_succeeded(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    finished: list[tuple[AnalysisStatus, str | None]] = []
    reporter = FakeReporter()

    async def load_state(_ctx: Any) -> PipelineState:
        return _state()

    async def ok(_ctx: Any, _state: PipelineState) -> None:
        return None

    async def set_running(_ctx: Any) -> None:
        return None

    async def set_finished(_ctx: Any, status: AnalysisStatus, error: str | None) -> None:
        finished.append((status, error))

    monkeypatch.setattr(runner, "load_state", load_state)
    monkeypatch.setattr(runner, "_set_running", set_running)
    monkeypatch.setattr(runner, "_set_finished", set_finished)
    monkeypatch.setattr(runner, "STAGES", (("verify", 92, 100, ok),))
    ctx = SimpleNamespace(reporter=reporter, analysis_id=uuid.uuid4())
    await runner.run_pipeline(ctx)  # type: ignore[arg-type]

    assert finished == [(AnalysisStatus.SUCCEEDED, None)]
    assert reporter.updates[-1][1] == 100
