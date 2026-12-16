from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core import clock


@dataclass
class ProgressReporter:
    sessionmaker: async_sessionmaker[AsyncSession]
    redis: Any
    analysis_id: uuid.UUID
    now: Callable[[], datetime] = clock.now

    async def update(self, stage: str, progress: int, message: str) -> None:
        from sqlalchemy import update

        from app.db.models.analysis import Analysis
        from app.schemas.api import ProgressEvent

        progress = max(0, min(100, progress))
        async with self.sessionmaker() as session:
            await session.execute(
                update(Analysis)
                .where(Analysis.id == self.analysis_id)
                .values(stage=stage, progress=progress)
            )
            await session.commit()
            analysis = await session.get(Analysis, self.analysis_id)
            if analysis is None:
                return
            status_value = analysis.status
        event = ProgressEvent(
            analysis_id=self.analysis_id,
            status=status_value,
            stage=stage,
            progress=progress,
            message=message,
            at=self.now(),
        )
        payload = event.model_dump_json()
        channel = f"analysis:{self.analysis_id}"
        await self.redis.publish(channel, payload)
        await self.redis.set(f"analysis:{self.analysis_id}:last", payload, ex=3600)
