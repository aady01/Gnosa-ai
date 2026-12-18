from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_FILE = Path(__file__).resolve().parents[4] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Database and Redis
    postgres_user: str = "gnosa"
    postgres_password: str = "change-me-dev-only"
    postgres_db: str = "gnosa"
    postgres_port: int = 5433
    redis_port: int = 6380
    database_url: str
    redis_url: str

    # App
    cors_origins: str = "http://localhost:3000"
    dev_user_email: str = "dev@example.com"
    log_level: str = "INFO"

    # LLM
    llm_provider: Literal["anthropic", "gemini", "fake"] = "fake"
    anthropic_api_key: str = ""
    gemini_api_key: str = ""
    llm_model_extraction: str = ""
    llm_model_synthesis: str = ""
    gemini_rpm: int | None = Field(default=None, ge=1)
    gemini_max_retries: int = Field(default=3, ge=0)

    # Embeddings
    embedding_provider: Literal["voyage", "fake"] = "fake"
    voyage_api_key: str = ""
    embedding_model: str = ""
    embedding_dim: int = 1024
    embedding_batch_size: int = Field(default=64, ge=1)
    voyage_rpm: int | None = Field(default=None, ge=1)
    voyage_tpm: int | None = Field(default=None, ge=1)

    # Search
    search_provider: Literal["firecrawl", "fake"] = "fake"
    firecrawl_api_key: str = ""
    blocked_domains: str = "glassdoor.com,leetcode.com,teamblind.com"

    # Storage
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_dir: str = "../../data/uploads"

    # Retrieval
    reranker: str = "none"
    recency_months: int = 12
    recency_half_life_days: int = 180
    unknown_date_weight: float = 0.5
    dedup_threshold: float = 0.88
    hnsw_ef_search: int = 100

    # Research
    research_ttl_days: int = 21
    research_max_queries: int = 8
    research_max_pages: int = 15
    extract_chars: int = 12000
    link_recheck_days: int = 7

    # Map and scoring
    map_max_nodes: int = 40
    role_prior_min: float = 0.3
    resume_sim_low: float = 0.25
    resume_sim_high: float = 0.60
    score_w_jd: float = 0.35
    score_w_role: float = 0.25
    score_w_evidence: float = 0.40
    score_evidence_saturation: int = 6
    gap_mult_min: float = 0.6
    gap_mult_max: float = 1.4
    bucket_high: float = 0.66
    bucket_medium: float = 0.33

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def blocked_domain_list(self) -> list[str]:
        return [d.strip().lower() for d in self.blocked_domains.split(",") if d.strip()]

    @model_validator(mode="after")
    def _validate_provider_credentials(self) -> Settings:
        if self.llm_provider == "anthropic":
            missing = [
                name
                for name, value in (
                    ("ANTHROPIC_API_KEY", self.anthropic_api_key),
                    ("LLM_MODEL_EXTRACTION", self.llm_model_extraction),
                    ("LLM_MODEL_SYNTHESIS", self.llm_model_synthesis),
                )
                if not value
            ]
            if missing:
                raise ValueError("LLM_PROVIDER=anthropic requires: " + ", ".join(missing))
        if self.llm_provider == "gemini":
            missing = [
                name
                for name, value in (
                    ("GEMINI_API_KEY", self.gemini_api_key),
                    ("LLM_MODEL_EXTRACTION", self.llm_model_extraction),
                    ("LLM_MODEL_SYNTHESIS", self.llm_model_synthesis),
                )
                if not value
            ]
            if missing:
                raise ValueError("LLM_PROVIDER=gemini requires: " + ", ".join(missing))
        if self.embedding_provider == "voyage":
            missing = [
                name
                for name, value in (
                    ("VOYAGE_API_KEY", self.voyage_api_key),
                    ("EMBEDDING_MODEL", self.embedding_model),
                )
                if not value
            ]
            if missing:
                raise ValueError("EMBEDDING_PROVIDER=voyage requires: " + ", ".join(missing))
        if self.search_provider == "firecrawl" and not self.firecrawl_api_key:
            raise ValueError("SEARCH_PROVIDER=firecrawl requires: FIRECRAWL_API_KEY")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
