from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin
from app.db.types import enum_type
from app.schemas.enums import PriorityBucket, TopicCategory, TopicOrigin


class RevisionMap(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "revision_maps"

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    research_run_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("research_runs.id", ondelete="SET NULL"), nullable=True
    )
    summary: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)


class MapNode(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "map_nodes"
    __table_args__ = (
        UniqueConstraint("map_id", "topic_key", name="uq_map_nodes_map_topic"),
        CheckConstraint("priority >= 0 AND priority <= 1", name="priority_range"),
        Index("ix_map_nodes_map_id", "map_id"),
        Index("ix_map_nodes_parent_id", "parent_id"),
    )

    map_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("revision_maps.id", ondelete="CASCADE"), nullable=False
    )
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("map_nodes.id", ondelete="CASCADE"), nullable=True
    )
    topic_key: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[TopicCategory] = mapped_column(
        enum_type(TopicCategory, "topic_category"), nullable=False
    )
    origin: Mapped[TopicOrigin] = mapped_column(
        enum_type(TopicOrigin, "topic_origin"), nullable=False
    )
    priority: Mapped[float] = mapped_column(Float, nullable=False)
    priority_bucket: Mapped[PriorityBucket] = mapped_column(
        enum_type(PriorityBucket, "priority_bucket"), nullable=False
    )
    est_hours: Mapped[float] = mapped_column(Float, nullable=False)
    personal_weight: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    evidence_count: Mapped[int] = mapped_column(Integer, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    resources: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    practice_questions: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    done: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    in_jd: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    draft: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)


class MapNodeEvidence(Base):
    __tablename__ = "map_node_evidence"

    node_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("map_nodes.id", ondelete="CASCADE"), primary_key=True
    )
    record_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("interview_records.id", ondelete="CASCADE"), primary_key=True
    )
