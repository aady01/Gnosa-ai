from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core import clock
from app.core.config import Settings
from app.pipeline.progress import ProgressReporter
from app.providers.embeddings.base import EmbeddingProvider
from app.providers.llm.base import LLMClient
from app.providers.search.base import SearchProvider
from app.providers.storage.base import StorageBackend
from app.retrieval.hybrid import RetrievedRecord
from app.schemas.enums import PriorityBucket, TopicOrigin
from app.schemas.jd import JDParsed
from app.schemas.resume import GapAnalysis, ResumeParsed
from app.services.taxonomy import ResourceEntry, Taxonomy, Topic


@dataclass
class TopicCandidate:
    topic: Topic
    in_jd: bool
    n_sources: int
    avg_confidence: float
    strength: float
    gap: float
    priority: float
    bucket: PriorityBucket
    est_hours: float
    confidence: float
    origin: TopicOrigin
    evidence: list[RetrievedRecord] = field(default_factory=list)


@dataclass
class PipelineState:
    user_id: uuid.UUID
    resume_id: uuid.UUID
    jd_id: uuid.UUID
    resume_text: str = ""
    jd_text: str = ""
    company: str = ""
    company_norm: str = ""
    role_title: str = ""
    role_family: Any = None
    level_band: Any = None
    parsed_resume: ResumeParsed | None = None
    parsed_jd: JDParsed | None = None
    gap_analysis: GapAnalysis | None = None
    research_run_id: uuid.UUID | None = None
    candidates: list[TopicCandidate] = field(default_factory=list)
    untagged_records: int = 0
    map_id: uuid.UUID | None = None
    current_stage: str = "parse_inputs"


@dataclass
class PipelineContext:
    sessionmaker: async_sessionmaker[AsyncSession]
    settings: Settings
    llm: LLMClient
    embedder: EmbeddingProvider
    search: SearchProvider
    storage: StorageBackend
    redis: Any
    taxonomy: Taxonomy
    priors: dict[str, dict[str, dict[str, float]]]
    resources: dict[str, list[ResourceEntry]]
    reporter: ProgressReporter
    analysis_id: uuid.UUID
    force_refresh: bool = False
    now: Callable[[], datetime] = clock.now
