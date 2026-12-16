from __future__ import annotations

from app.schemas.common import Strict
from app.schemas.enums import LevelBand, RoleFamily


class JDParsed(Strict):
    role_title: str
    role_family: RoleFamily
    level_band: LevelBand
    required_skills: list[str]
    preferred_skills: list[str]
    responsibilities: list[str]
    topic_keys: list[str]
    years_experience_min: int | None = None
