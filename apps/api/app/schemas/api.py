from __future__ import annotations

from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, model_validator

from app.schemas.enums import (
    AnalysisStatus,
    LevelBand,
    PriorityBucket,
    ResourceKind,
    RoleFamily,
    TopicCategory,
    TopicOrigin,
)
from app.schemas.resume import GapAnalysis


class ResumeOut(BaseModel):
    id: UUID
    filename: str
    created_at: datetime


class AnalysisCreate(BaseModel):
    resume_id: UUID
    company: str = Field(min_length=1, max_length=100)
    role_title: str = Field(min_length=1, max_length=150)
    jd_text: str | None = None
    jd_url: HttpUrl | None = None
    level_band: LevelBand | None = None
    role_family: RoleFamily | None = None
    force_refresh: bool = False

    @model_validator(mode="after")
    def _check_jd_source(self) -> AnalysisCreate:
        has_text = self.jd_text is not None
        has_url = self.jd_url is not None
        if has_text == has_url:
            raise ValueError("exactly one of jd_text and jd_url must be provided")
        if self.jd_text is not None and not (200 <= len(self.jd_text) <= 20000):
            raise ValueError("jd_text must be between 200 and 20000 characters")
        return self


class AnalysisOut(BaseModel):
    id: UUID
    status: AnalysisStatus
    stage: str | None
    progress: int
    error: str | None
    gap_analysis: GapAnalysis | None
    map_id: UUID | None
    created_at: datetime
    finished_at: datetime | None


class PracticeQuestionOut(BaseModel):
    evidence_id: UUID
    text: str
    source_url: str
    reported_date: date | None


class ResourceOut(BaseModel):
    title: str
    url: str
    kind: ResourceKind


class MapNodeOut(BaseModel):
    id: UUID
    topic_key: str
    title: str
    category: TopicCategory
    origin: TopicOrigin
    priority: float
    priority_bucket: PriorityBucket
    est_hours: float
    personal_weight: float
    confidence: float
    evidence_count: int
    rationale: str
    study_tip: str
    resources: list[ResourceOut]
    practice_questions: list[PracticeQuestionOut]
    notes: str
    done: bool
    in_jd: bool
    children: list[MapNodeOut] = Field(default_factory=list)


class MapOut(BaseModel):
    id: UUID
    analysis_id: UUID
    overview: str
    summary: dict[str, Any]
    nodes: list[MapNodeOut]


class MapNodePatch(BaseModel):
    done: bool | None = None
    notes: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def _at_least_one(self) -> MapNodePatch:
        if self.done is None and self.notes is None:
            raise ValueError("at least one of done or notes must be set")
        return self


class ProgressEvent(BaseModel):
    analysis_id: UUID
    status: AnalysisStatus
    stage: str | None
    progress: int
    message: str
    at: datetime


MapNodeOut.model_rebuild()
