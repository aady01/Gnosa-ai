from __future__ import annotations

from uuid import UUID

from pydantic import Field

from app.schemas.common import Strict


class MapNodeDraft(Strict):
    topic_key: str
    title: str = Field(max_length=120)
    rationale: str = Field(max_length=300)
    study_tip: str = Field(max_length=300)
    practice_record_ids: list[UUID] = Field(default_factory=list, max_length=8)


class MapDraft(Strict):
    overview: str = Field(max_length=800)
    nodes: list[MapNodeDraft]
