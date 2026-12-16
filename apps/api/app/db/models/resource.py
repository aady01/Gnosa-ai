from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Index, SmallInteger, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin
from app.db.types import enum_type
from app.schemas.enums import ResourceKind, ResourceOrigin


class Resource(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "resources"
    __table_args__ = (Index("ix_resources_topic_key", "topic_key"),)

    url: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[ResourceKind] = mapped_column(
        enum_type(ResourceKind, "resource_kind"), nullable=False
    )
    topic_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    origin: Mapped[ResourceOrigin] = mapped_column(
        enum_type(ResourceOrigin, "resource_origin"), nullable=False
    )
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    status_code: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
