from __future__ import annotations

import pytest

from app.schemas.enums import LevelBand, RoleFamily
from app.services.taxonomy import (
    Taxonomy,
    TaxonomyError,
    load_resources,
    load_role_priors,
    load_taxonomy,
    parse_priors,
    parse_resources,
    parse_topics,
    role_prior,
)

FAKE_PAGE_TOPICS = {
    "dsa_arrays_strings",
    "dsa_hashing",
    "dsa_heaps",
    "dsa_complexity_analysis",
    "dsa_trees",
    "dsa_stacks_queues",
    "dsa_dynamic_programming",
    "dsa_graphs",
    "system_design_fundamentals",
    "system_design_caching",
    "system_design_sql_nosql",
    "system_design_sharding_replication",
    "system_design_scaling",
    "cs_os",
    "cs_concurrency",
    "cs_dbms_sql",
    "cs_networks",
    "cs_oop",
    "behavioral_star",
    "behavioral_conflict_leadership",
    "behavioral_project_deep_dive",
    "company_code_comprehension",
    "company_ai_assisted_coding",
    "company_values_alignment",
    "modern_ai_llm_fundamentals",
    "modern_ai_transformers",
    "modern_ai_rag",
    "modern_ai_embeddings",
    "modern_ai_finetuning_vs_rag",
    "modern_ai_evaluation",
}


def test_shipped_taxonomy_is_valid_and_large_enough() -> None:
    taxonomy = load_taxonomy()
    assert len(taxonomy.topics) >= 45
    assert taxonomy.keys
    assert FAKE_PAGE_TOPICS <= set(taxonomy.keys)


def test_category_coverage() -> None:
    categories = {topic.category.value for topic in load_taxonomy().topics}
    assert categories == {
        "cs_fundamentals",
        "dsa",
        "system_design",
        "low_level_design",
        "modern_ai",
        "company_specific",
        "behavioral",
        "role_specific",
    }


def test_shipped_priors_reference_known_topics() -> None:
    priors = load_role_priors()
    assert {"generic_swe", "backend", "fullstack", "frontend", "ml_ai"} <= set(priors)
    assert role_prior(priors, RoleFamily.BACKEND, RoleFamily.BACKEND, "cs_dbms_sql") > 0


def test_shipped_resources_are_valid() -> None:
    assert isinstance(load_resources(), dict)


def _topic(key: str, parent: str | None = None) -> dict[str, object]:
    return {
        "key": key,
        "name": key,
        "category": "dsa",
        "parent": parent,
        "keywords": [key],
        "base_hours": 2,
    }


def test_duplicate_topic_key_rejected() -> None:
    with pytest.raises(TaxonomyError):
        parse_topics({"topics": [_topic("a"), _topic("a")]})


def test_unknown_parent_rejected() -> None:
    with pytest.raises(TaxonomyError):
        parse_topics({"topics": [_topic("a", parent="missing")]})


def test_self_parent_rejected() -> None:
    with pytest.raises(TaxonomyError):
        parse_topics({"topics": [_topic("a", parent="a")]})


def test_prior_unknown_topic_rejected() -> None:
    taxonomy = Taxonomy(parse_topics({"topics": [_topic("a")]}))
    with pytest.raises(TaxonomyError):
        parse_priors({"priors": {"backend": {"all": {"missing": 0.5}}}}, taxonomy)


def test_prior_out_of_range_rejected() -> None:
    taxonomy = Taxonomy(parse_topics({"topics": [_topic("a")]}))
    with pytest.raises(TaxonomyError):
        parse_priors({"priors": {"backend": {"all": {"a": 1.5}}}}, taxonomy)


def test_prior_unknown_family_rejected() -> None:
    taxonomy = Taxonomy(parse_topics({"topics": [_topic("a")]}))
    with pytest.raises(TaxonomyError):
        parse_priors({"priors": {"wizard": {"all": {"a": 0.5}}}}, taxonomy)


def test_resource_unknown_topic_rejected() -> None:
    taxonomy = Taxonomy(parse_topics({"topics": [_topic("a")]}))
    with pytest.raises(TaxonomyError):
        parse_resources(
            {"resources": {"missing": [{"title": "t", "url": "https://x.test", "kind": "docs"}]}},
            taxonomy,
        )


def test_prior_falls_back_to_generic_and_all() -> None:
    priors = {
        "generic_swe": {"all": {"a": 0.4}},
        "backend": {"mid": {"a": 0.9}},
    }
    assert role_prior(priors, RoleFamily.BACKEND, LevelBand.MID, "a") == 0.9
    assert role_prior(priors, RoleFamily.FRONTEND, LevelBand.SENIOR, "a") == 0.4
