from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.schemas.common import Strict
from app.schemas.enums import Importance, LevelBand, SkillStatus


class ExperienceItem(Strict):
    company: str
    title: str
    start: str | None = None
    end: str | None = None
    bullets: list[str] = Field(default_factory=list)


class ProjectItem(Strict):
    name: str
    tech: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)


class ResumeParsed(Strict):
    skills: list[str]
    experience: list[ExperienceItem]
    projects: list[ProjectItem]
    education: list[str]
    total_years_experience: float | None = None
    level_band: LevelBand = LevelBand.UNKNOWN


class SkillMatch(Strict):
    skill: str
    importance: Importance
    status: SkillStatus
    resume_evidence: str | None = None


class BulletSuggestion(Strict):
    original: str
    suggested: str
    reason: str


class GapAnalysis(Strict):
    overall_fit: Literal["strong", "moderate", "weak"]
    summary: str = Field(max_length=600)
    skills: list[SkillMatch]
    ats_keyword_gaps: list[str]
    bullet_suggestions: list[BulletSuggestion] = Field(max_length=10)
