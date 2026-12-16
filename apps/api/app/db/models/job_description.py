from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import ForeignKey, Index, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin
from app.db.types import enum_type
from app.schemas.enums import LevelBand, RoleFamily


class JobDescription(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "job_descriptions"
    __table_args__ = (
        Index(
            "ix_job_descriptions_company_role_level",
            "company_norm",
            "role_family",
            "level_band",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    company: Mapped[str] = mapped_column(Text, nullable=False)
    company_norm: Mapped[str] = mapped_column(Text, nullable=False)
    role_title: Mapped[str] = mapped_column(Text, nullable=False)
    role_family: Mapped[RoleFamily] = mapped_column(
        enum_type(RoleFamily, "role_family"), nullable=False
    )
    level_band: Mapped[LevelBand] = mapped_column(
        enum_type(LevelBand, "level_band"), nullable=False
    )
    parsed: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
