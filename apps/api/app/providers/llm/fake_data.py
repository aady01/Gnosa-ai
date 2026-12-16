from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from app.providers.search.fake import load_pages
from app.schemas.enums import Importance, LevelBand, RoleFamily, SkillStatus
from app.schemas.jd import JDParsed
from app.schemas.research import ExtractedRecords
from app.schemas.resume import (
    BulletSuggestion,
    ExperienceItem,
    GapAnalysis,
    ProjectItem,
    ResumeParsed,
    SkillMatch,
)
from app.schemas.revision_map import MapDraft, MapNodeDraft

Responder = Callable[[str, str], BaseModel]

SAMPLE_RESUME_TEXT = """Jordan Rivera
jordan.rivera@example.com | +1 555-0100 | github.com/jordanrivera

Summary
Backend engineer with 5 years of experience building distributed services.

Skills
Python, Go, PostgreSQL, Redis, Kafka, Docker, Kubernetes, AWS

Experience
Acme Systems - Senior Backend Engineer (2021 - Present)
- Built a payment service in Python handling 2M transactions per day
- Reduced p99 latency by 40 percent by adding a Redis cache layer

Projects
Gnosa Demo - Python, PostgreSQL
- Implemented hybrid retrieval on top of pgvector and Postgres full text search

Education
BSc Computer Science, State University
"""

SAMPLE_JD_TEXT = """Acme Robotics is hiring a Senior Backend Engineer to build the
services that power our warehouse robots. You will design APIs, own data models in
PostgreSQL, and keep latency low under heavy load. Experience with caching, message
queues, and distributed systems is required. You will collaborate with ML engineers to
serve models and will help shape our engineering standards. Strong Python and SQL skills
are required. Experience with Redis, Kafka and Kubernetes is preferred.
"""


def sample_resume_parsed() -> ResumeParsed:
    return ResumeParsed(
        skills=["Python", "Go", "PostgreSQL", "Redis", "Kafka", "Docker", "Kubernetes", "AWS"],
        experience=[
            ExperienceItem(
                company="Acme Systems",
                title="Senior Backend Engineer",
                start="2021",
                end="Present",
                bullets=[
                    "Built a payment service in Python handling 2M transactions per day",
                    "Reduced p99 latency by 40 percent by adding a Redis cache layer",
                ],
            )
        ],
        projects=[
            ProjectItem(
                name="Gnosa Demo",
                tech=["Python", "PostgreSQL"],
                bullets=[
                    "Implemented hybrid retrieval on top of pgvector and Postgres full text search"
                ],
            )
        ],
        education=["BSc Computer Science, State University"],
        total_years_experience=5.0,
        level_band=LevelBand.SENIOR,
    )


def sample_jd_parsed() -> JDParsed:
    return JDParsed(
        role_title="Senior Backend Engineer",
        role_family=RoleFamily.BACKEND,
        level_band=LevelBand.SENIOR,
        required_skills=["Python", "SQL", "PostgreSQL", "distributed systems"],
        preferred_skills=["Redis", "Kafka", "Kubernetes"],
        responsibilities=[
            "Design APIs and own data models",
            "Keep latency low under heavy load",
            "Collaborate with ML engineers",
        ],
        topic_keys=[
            "cs_dbms_sql",
            "system_design_fundamentals",
            "system_design_caching",
            "dsa_hashing",
        ],
        years_experience_min=4,
    )


def sample_gap_analysis() -> GapAnalysis:
    return GapAnalysis(
        overall_fit="moderate",
        summary="Strong backend background with relevant caching and database work.",
        skills=[
            SkillMatch(
                skill="Python",
                importance=Importance.REQUIRED,
                status=SkillStatus.MATCHED,
                resume_evidence="Built a payment service in Python",
            ),
            SkillMatch(
                skill="Kafka",
                importance=Importance.PREFERRED,
                status=SkillStatus.WEAK,
                resume_evidence=None,
            ),
            SkillMatch(
                skill="distributed systems",
                importance=Importance.REQUIRED,
                status=SkillStatus.MISSING,
                resume_evidence=None,
            ),
        ],
        ats_keyword_gaps=["distributed systems", "warehouse automation"],
        bullet_suggestions=[
            BulletSuggestion(
                original="Built a payment service in Python handling 2M transactions per day",
                suggested=(
                    "Built a Python payment service handling 2M transactions per day "
                    "at 99.9% availability"
                ),
                reason="Adds scale and reliability signals the job description asks for.",
            )
        ],
    )


def extraction_responder(_system: str, user: str) -> BaseModel:
    match = re.search(r"PAGE_URL:\s*(\S+)", user)
    if not match:
        return ExtractedRecords(records=[])
    url = match.group(1)
    for page in load_pages():
        if page.url == url:
            return ExtractedRecords(records=list(page.records))
    return ExtractedRecords(records=[])


def _payload(user: str) -> dict[str, Any]:
    _, _, rest = user.partition("PAYLOAD_JSON:")
    data: dict[str, Any] = json.loads(rest.strip())
    return data


def map_responder(_system: str, user: str) -> BaseModel:
    payload = _payload(user)
    candidates: list[dict[str, Any]] = payload.get("candidates", [])
    nodes: list[MapNodeDraft] = []
    for candidate in candidates:
        evidence_ids = [UUID(str(e["id"])) for e in candidate.get("evidence", [])][:2]
        nodes.append(
            MapNodeDraft(
                topic_key=str(candidate["topic_key"]),
                title=str(candidate.get("name") or candidate["topic_key"])[:120],
                rationale="Included because it matches the job description and evidence.",
                study_tip="Review the fundamentals, then practise with a timed example.",
                practice_record_ids=evidence_ids,
            )
        )
    return MapDraft(overview="A tailored preparation map.", nodes=nodes)


def default_responders() -> dict[type[BaseModel], Responder]:
    return {
        ResumeParsed: lambda _s, _u: sample_resume_parsed(),
        JDParsed: lambda _s, _u: sample_jd_parsed(),
        GapAnalysis: lambda _s, _u: sample_gap_analysis(),
        ExtractedRecords: extraction_responder,
        MapDraft: map_responder,
    }
