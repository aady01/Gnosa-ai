from __future__ import annotations

from pathlib import Path

import pytest

from app.services.resume_parser import UnparseableResumeError, parse
from tests.fixtures.make_fixtures import write_fixtures


@pytest.fixture(scope="module")
def fixtures_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return Path(write_fixtures(tmp_path_factory.mktemp("fixtures"))["pdf"]).parent


def test_parse_pdf(fixtures_dir: Path) -> None:
    data = (fixtures_dir / "resume.pdf").read_bytes()
    text = parse("resume.pdf", data)
    assert "Jordan Rivera" in text
    assert len(text) > 200


def test_parse_docx(fixtures_dir: Path) -> None:
    data = (fixtures_dir / "resume.docx").read_bytes()
    text = parse("resume.docx", data)
    assert "Acme Systems" in text
    assert len(text) > 200


def test_unsupported_type_raises() -> None:
    with pytest.raises(UnparseableResumeError):
        parse("resume.txt", b"x" * 300)


def test_too_short_raises() -> None:
    with pytest.raises(UnparseableResumeError):
        parse("resume.pdf", b"%PDF-1.4 tiny")
