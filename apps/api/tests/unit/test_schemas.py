from __future__ import annotations

import uuid

import pytest
from pydantic import ValidationError

from app.schemas.api import AnalysisCreate, MapNodePatch
from app.schemas.common import inline_json_schema
from app.schemas.resume import ResumeParsed


def test_inline_json_schema_has_no_refs() -> None:
    schema = inline_json_schema(ResumeParsed)
    text = str(schema)
    assert "$ref" not in text
    assert "$defs" not in text


def _create(**kwargs: object) -> AnalysisCreate:
    base: dict[str, object] = {
        "resume_id": uuid.uuid4(),
        "company": "Acme Robotics",
        "role_title": "Senior Backend Engineer",
    }
    base.update(kwargs)
    return AnalysisCreate(**base)  # type: ignore[arg-type]


def test_analysis_requires_exactly_one_jd_source() -> None:
    with pytest.raises(ValidationError):
        _create()
    with pytest.raises(ValidationError):
        _create(jd_text="x" * 300, jd_url="https://example.com")


def test_analysis_jd_text_length_enforced() -> None:
    with pytest.raises(ValidationError):
        _create(jd_text="too short")


def test_analysis_accepts_valid_text() -> None:
    model = _create(jd_text="y" * 250)
    assert model.jd_text is not None


def test_map_node_patch_requires_a_field() -> None:
    with pytest.raises(ValidationError):
        MapNodePatch()
    assert MapNodePatch(done=True).done is True
