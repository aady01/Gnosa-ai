from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Index, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin
from app.db.types import enum_type
from app.schemas.enums import LevelBand, RoleFamily, RunStatus


class ResearchRun(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "research_runs"

    company_norm: Mapped[str] = mapped_column(Text, nullable=False)
    role_family: Mapped[RoleFamily] = mapped_column(
        enum_type(RoleFamily, "role_family"), nullable=False
    )
    level_band: Mapped[LevelBand] = mapped_column(
        enum_type(LevelBand, "level_band"), nullable=False
    )
    status: Mapped[RunStatus] = mapped_column(enum_type(RunStatus, "run_status"), nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    stats: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


Index(
    "ix_research_runs_cache",
    ResearchRun.company_norm,
    ResearchRun.role_family,
    ResearchRun.level_band,
    ResearchRun.status,
    ResearchRun.finished_at.desc(),
)
