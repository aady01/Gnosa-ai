from __future__ import annotations

import uuid
from datetime import date

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CheckConstraint,
    Computed,
    Date,
    Float,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
)
from sqlalchemy import text as sa_text
from sqlalchemy.dialects.postgresql import ARRAY, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import get_settings
from app.db.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin
from app.db.types import enum_type
from app.schemas.enums import LevelBand, RecordType, RoleFamily, RoundType


class InterviewRecord(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "interview_records"
    __table_args__ = (
        UniqueConstraint("source_id", "text_hash", name="uq_interview_records_source_text"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="confidence_range"),
        Index(
            "ix_interview_records_company_role_level",
            "company_norm",
            "role_family",
            "level_band",
        ),
        Index("ix_interview_records_reported_date", "reported_date"),
        Index("ix_interview_records_cluster_id", "cluster_id"),
        Index("ix_interview_records_tsv_gin", "tsv", postgresql_using="gin"),
        Index(
            "ix_interview_records_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sources.id", ondelete="CASCADE"), nullable=False
    )
    research_run_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("research_runs.id", ondelete="SET NULL"), nullable=True
    )
    company_norm: Mapped[str] = mapped_column(Text, nullable=False)
    role_family: Mapped[RoleFamily] = mapped_column(
        enum_type(RoleFamily, "role_family"), nullable=False
    )
    level_band: Mapped[LevelBand] = mapped_column(
        enum_type(LevelBand, "level_band"), nullable=False
    )
    record_type: Mapped[RecordType] = mapped_column(
        enum_type(RecordType, "record_type"), nullable=False
    )
    round_type: Mapped[RoundType | None] = mapped_column(
        enum_type(RoundType, "round_type"), nullable=True
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    text_hash: Mapped[str] = mapped_column(Text, nullable=False)
    topic_keys: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=sa_text("'{}'::text[]")
    )
    evidence_snippet: Mapped[str] = mapped_column(Text, nullable=False)
    reported_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    cluster_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    embedding: Mapped[list[float]] = mapped_column(
        Vector(get_settings().embedding_dim), nullable=False
    )
    tsv: Mapped[str] = mapped_column(
        TSVECTOR,
        Computed("to_tsvector('english', text)", persisted=True),
        nullable=False,
    )
