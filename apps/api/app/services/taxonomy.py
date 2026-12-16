from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, TypeAdapter, field_validator

from app.schemas.enums import LevelBand, ResourceKind, RoleFamily, TopicCategory

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
_KEY = re.compile(r"^[a-z0-9_]+$")
_PRIOR_LEVELS = {"all"} | {band.value for band in LevelBand}


class TaxonomyError(ValueError):
    pass


class Topic(BaseModel):
    key: str
    name: str
    category: TopicCategory
    parent: str | None = None
    keywords: list[str] = Field(min_length=1)
    base_hours: float = Field(ge=0.5, le=12)

    @field_validator("key")
    @classmethod
    def _valid_key(cls, value: str) -> str:
        if not _KEY.match(value):
            raise ValueError(f"topic key must be snake_case: {value!r}")
        return value

    @field_validator("keywords")
    @classmethod
    def _lower_keywords(cls, values: list[str]) -> list[str]:
        return [v.strip().lower() for v in values if v.strip()]


class ResourceEntry(BaseModel):
    title: str
    url: str
    kind: ResourceKind


class Taxonomy:
    def __init__(self, topics: list[Topic]) -> None:
        self.topics = topics
        self._by_key = {topic.key: topic for topic in topics}

    def __contains__(self, key: object) -> bool:
        return key in self._by_key

    def get(self, key: str) -> Topic | None:
        return self._by_key.get(key)

    @property
    def keys(self) -> list[str]:
        return list(self._by_key)

    def children(self, parent: str) -> list[Topic]:
        return [topic for topic in self.topics if topic.parent == parent]

    def roots(self) -> list[Topic]:
        return [topic for topic in self.topics if topic.parent is None]


def parse_topics(raw: Any) -> list[Topic]:
    if not isinstance(raw, dict) or not isinstance(raw.get("topics"), list):
        raise TaxonomyError("topics.yaml must contain a `topics` list")
    topics = TypeAdapter(list[Topic]).validate_python(raw["topics"])

    seen: set[str] = set()
    for topic in topics:
        if topic.key in seen:
            raise TaxonomyError(f"duplicate topic key: {topic.key}")
        seen.add(topic.key)
    for topic in topics:
        if topic.parent is not None and topic.parent not in seen:
            raise TaxonomyError(f"unknown parent {topic.parent!r} for topic {topic.key!r}")
        if topic.parent == topic.key:
            raise TaxonomyError(f"topic {topic.key!r} cannot be its own parent")
    return topics


def load_topic_list() -> list[Topic]:
    raw: Any = yaml.safe_load((DATA_DIR / "topics.yaml").read_text(encoding="utf-8"))
    return parse_topics(raw)


@lru_cache(maxsize=1)
def load_taxonomy() -> Taxonomy:
    return Taxonomy(load_topic_list())


def parse_priors(raw: Any, taxonomy: Taxonomy) -> dict[str, dict[str, dict[str, float]]]:
    if not isinstance(raw, dict) or not isinstance(raw.get("priors"), dict):
        raise TaxonomyError("role_priors.yaml must contain a `priors` mapping")
    priors: dict[str, dict[str, dict[str, float]]] = {}
    for family, levels in raw["priors"].items():
        try:
            RoleFamily(family)
        except ValueError as exc:
            raise TaxonomyError(f"unknown role family in priors: {family!r}") from exc
        if not isinstance(levels, dict):
            raise TaxonomyError(f"priors for {family!r} must be a mapping")
        priors[family] = {}
        for level, values in levels.items():
            if level not in _PRIOR_LEVELS:
                raise TaxonomyError(f"unknown level band in priors: {level!r}")
            if not isinstance(values, dict):
                raise TaxonomyError(f"priors[{family!r}][{level!r}] must be a mapping")
            for topic_key, value in values.items():
                if topic_key not in taxonomy:
                    raise TaxonomyError(
                        f"prior references unknown topic {topic_key!r} for {family!r}"
                    )
                if not isinstance(value, int | float) or not 0.0 <= float(value) <= 1.0:
                    raise TaxonomyError(
                        f"prior for {topic_key!r} must be between 0 and 1, got {value!r}"
                    )
            priors[family][level] = {k: float(v) for k, v in values.items()}
    return priors


@lru_cache(maxsize=1)
def load_role_priors() -> dict[str, dict[str, dict[str, float]]]:
    raw: Any = yaml.safe_load((DATA_DIR / "role_priors.yaml").read_text(encoding="utf-8"))
    return parse_priors(raw, load_taxonomy())


def parse_resources(raw: Any, taxonomy: Taxonomy) -> dict[str, list[ResourceEntry]]:
    if not isinstance(raw, dict) or not isinstance(raw.get("resources"), dict):
        raise TaxonomyError("resources.yaml must contain a `resources` mapping")
    resources: dict[str, list[ResourceEntry]] = {}
    for topic_key, entries in raw["resources"].items():
        if topic_key not in taxonomy:
            raise TaxonomyError(f"resource references unknown topic {topic_key!r}")
        resources[topic_key] = TypeAdapter(list[ResourceEntry]).validate_python(entries)
    return resources


@lru_cache(maxsize=1)
def load_resources() -> dict[str, list[ResourceEntry]]:
    raw: Any = yaml.safe_load((DATA_DIR / "resources.yaml").read_text(encoding="utf-8"))
    return parse_resources(raw, load_taxonomy())


def role_prior(
    priors: dict[str, dict[str, dict[str, float]]],
    role_family: RoleFamily,
    level_band: LevelBand,
    topic_key: str,
) -> float:
    family = priors.get(role_family.value) or priors.get(RoleFamily.GENERIC_SWE.value) or {}
    for level in (level_band.value, "all"):
        values = family.get(level)
        if values and topic_key in values:
            return values[topic_key]
    return 0.0
