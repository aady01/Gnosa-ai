from __future__ import annotations

import math

from app.core.config import get_settings
from app.schemas.enums import PriorityBucket

_S = get_settings()


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def evidence_score(n_sources: int, *, saturation: int = _S.score_evidence_saturation) -> float:
    if n_sources <= 0:
        return 0.0
    return min(1.0, math.log1p(n_sources) / math.log1p(saturation))


def priority(
    in_jd: bool,
    role_prior: float,
    n_sources: int,
    gap: float,
    *,
    w_jd: float = _S.score_w_jd,
    w_role: float = _S.score_w_role,
    w_evidence: float = _S.score_w_evidence,
    gap_mult_min: float = _S.gap_mult_min,
    gap_mult_max: float = _S.gap_mult_max,
) -> float:
    base = w_jd * float(in_jd) + w_role * role_prior + w_evidence * evidence_score(n_sources)
    mult = gap_mult_min + (gap_mult_max - gap_mult_min) * clamp(gap)
    return clamp(base * mult)


def bucket(
    value: float,
    *,
    high: float = _S.bucket_high,
    medium: float = _S.bucket_medium,
) -> PriorityBucket:
    if value >= high:
        return PriorityBucket.HIGH
    if value >= medium:
        return PriorityBucket.MEDIUM
    return PriorityBucket.LOW


def est_hours(base_hours: float, gap: float) -> float:
    return round(base_hours * (0.5 + clamp(gap)), 1)


def confidence(in_jd: bool, n_sources: int, avg_record_confidence: float) -> float:
    if n_sources > 0:
        return min(1.0, 0.4 + 0.1 * n_sources) * clamp(avg_record_confidence)
    if in_jd:
        return 0.8
    return 0.5


def resume_strength(
    hit_in_experience: bool,
    hit_in_skills: bool,
    max_cosine: float,
    *,
    sim_low: float = _S.resume_sim_low,
    sim_high: float = _S.resume_sim_high,
) -> float:
    if hit_in_experience:
        return 1.0
    if hit_in_skills:
        return 0.6
    if sim_high <= sim_low:
        return 1.0 if max_cosine >= sim_high else 0.0
    return clamp((max_cosine - sim_low) / (sim_high - sim_low))


def gap_from_strength(strength: float) -> float:
    return clamp(1.0 - strength)
