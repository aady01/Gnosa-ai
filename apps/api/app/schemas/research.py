from __future__ import annotations

from datetime import date

from pydantic import Field

from app.schemas.common import Strict
from app.schemas.enums import LevelBand, RecordType, RoleFamily, RoundType


class ExtractedRecord(Strict):
    record_type: RecordType
    round_type: RoundType | None = None
    text: str = Field(min_length=8, max_length=500)
    topic_keys: list[str] = Field(default_factory=list)
    evidence_snippet: str = Field(min_length=8, max_length=400)
    reported_date: date | None = None
    role_family: RoleFamily = RoleFamily.GENERIC_SWE
    level_band: LevelBand = LevelBand.UNKNOWN
    confidence: float = Field(ge=0, le=1)


class ExtractedRecords(Strict):
    records: list[ExtractedRecord]
