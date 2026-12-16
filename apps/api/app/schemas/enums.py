from __future__ import annotations

from enum import StrEnum


class RoleFamily(StrEnum):
    BACKEND = "backend"
    FRONTEND = "frontend"
    FULLSTACK = "fullstack"
    ML_AI = "ml_ai"
    DATA = "data"
    DEVOPS_SRE = "devops_sre"
    MOBILE = "mobile"
    SDET = "sdet"
    GENERIC_SWE = "generic_swe"


class LevelBand(StrEnum):
    INTERN = "intern"
    NEW_GRAD = "new_grad"
    MID = "mid"
    SENIOR = "senior"
    STAFF_PLUS = "staff_plus"
    UNKNOWN = "unknown"


class RoundType(StrEnum):
    ONLINE_ASSESSMENT = "online_assessment"
    CODING = "coding"
    CODE_COMPREHENSION = "code_comprehension"
    SYSTEM_DESIGN = "system_design"
    LOW_LEVEL_DESIGN = "low_level_design"
    TECHNICAL_DEEP_DIVE = "technical_deep_dive"
    AI_ML = "ai_ml"
    BEHAVIORAL = "behavioral"
    HIRING_MANAGER = "hiring_manager"
    TAKE_HOME = "take_home"
    OTHER = "other"


class RecordType(StrEnum):
    QUESTION = "question"
    TOPIC = "topic"
    ROUND_FORMAT = "round_format"
    PROCESS_CHANGE = "process_change"


class TopicCategory(StrEnum):
    CS_FUNDAMENTALS = "cs_fundamentals"
    DSA = "dsa"
    SYSTEM_DESIGN = "system_design"
    LOW_LEVEL_DESIGN = "low_level_design"
    MODERN_AI = "modern_ai"
    COMPANY_SPECIFIC = "company_specific"
    BEHAVIORAL = "behavioral"
    ROLE_SPECIFIC = "role_specific"


class TopicOrigin(StrEnum):
    IN_JD = "in_jd"
    INFERRED_FROM_ROLE = "inferred_from_role"
    REPORTED_IN_INTERVIEWS = "reported_in_interviews"


class AnalysisStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class RunStatus(StrEnum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class Stage(StrEnum):
    PARSE_INPUTS = "parse_inputs"
    GAP_ANALYSIS = "gap_analysis"
    RESEARCH = "research"
    INFER_TOPICS = "infer_topics"
    BUILD_MAP = "build_map"
    VERIFY = "verify"


class PriorityBucket(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ResourceKind(StrEnum):
    ARTICLE = "article"
    VIDEO = "video"
    COURSE = "course"
    DOCS = "docs"
    PRACTICE = "practice"
    BOOK = "book"


class ResourceOrigin(StrEnum):
    CURATED = "curated"
    SEARCH = "search"


class SkillStatus(StrEnum):
    MATCHED = "matched"
    WEAK = "weak"
    MISSING = "missing"


class Importance(StrEnum):
    REQUIRED = "required"
    PREFERRED = "preferred"
