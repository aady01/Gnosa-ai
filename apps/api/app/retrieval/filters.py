from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from app.core.config import get_settings
from app.schemas.enums import LevelBand, RecordType, RoleFamily, RoundType

_ADJACENT: dict[LevelBand, set[LevelBand]] = {
    LevelBand.INTERN: {LevelBand.INTERN, LevelBand.NEW_GRAD},
    LevelBand.NEW_GRAD: {LevelBand.INTERN, LevelBand.NEW_GRAD, LevelBand.MID},
    LevelBand.MID: {LevelBand.NEW_GRAD, LevelBand.MID, LevelBand.SENIOR},
    LevelBand.SENIOR: {LevelBand.MID, LevelBand.SENIOR, LevelBand.STAFF_PLUS},
    LevelBand.STAFF_PLUS: {LevelBand.SENIOR, LevelBand.STAFF_PLUS},
    LevelBand.UNKNOWN: {LevelBand.UNKNOWN},
}


@dataclass(frozen=True)
class RetrievalFilters:
    company_norm: str
    role_families: Sequence[RoleFamily]
    level_bands: Sequence[LevelBand]
    round_types: Sequence[RoundType] | None = None
    record_types: Sequence[RecordType] | None = None
    topic_keys: Sequence[str] | None = None
    since: date | None = None
    include_unknown_date: bool = True


def default_role_families(target: RoleFamily) -> list[RoleFamily]:
    if target == RoleFamily.GENERIC_SWE:
        return [RoleFamily.GENERIC_SWE]
    return [target, RoleFamily.GENERIC_SWE]


def default_level_bands(target: LevelBand) -> list[LevelBand]:
    bands = _ADJACENT.get(target, {target})
    return [*bands, LevelBand.UNKNOWN]


def default_since(today: date) -> date:
    return today - timedelta(days=get_settings().recency_months * 30)


def build_filters(filters: RetrievalFilters, today: date) -> tuple[str, dict[str, Any]]:
    clauses = ["company_norm = :company_norm"]
    params: dict[str, Any] = {"company_norm": filters.company_norm}

    clauses.append("role_family = ANY(CAST(:role_families AS text[]))")
    params["role_families"] = [band.value for band in filters.role_families]

    clauses.append("level_band = ANY(CAST(:level_bands AS text[]))")
    params["level_bands"] = [band.value for band in filters.level_bands]

    if filters.round_types is not None:
        clauses.append("round_type = ANY(CAST(:round_types AS text[]))")
        params["round_types"] = [rt.value for rt in filters.round_types]

    if filters.record_types is not None:
        clauses.append("record_type = ANY(CAST(:record_types AS text[]))")
        params["record_types"] = [rt.value for rt in filters.record_types]

    if filters.topic_keys is not None:
        clauses.append("topic_keys && CAST(:topic_keys AS text[])")
        params["topic_keys"] = list(filters.topic_keys)

    since = filters.since if filters.since is not None else default_since(today)
    clauses.append("(reported_date >= :since OR (reported_date IS NULL AND :include_unknown_date))")
    params["since"] = since
    params["include_unknown_date"] = filters.include_unknown_date

    return " AND ".join(clauses), params
