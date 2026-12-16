from __future__ import annotations

from io import BytesIO
from pathlib import Path

MAX_RESUME_BYTES = 5 * 1024 * 1024
MIN_TEXT_CHARS = 200


class UnparseableResumeError(Exception):
    pass


def _parse_pdf(data: bytes) -> str:
    import pdfplumber

    parts: list[str] = []
    with pdfplumber.open(BytesIO(data)) as pdf:
        for page in pdf.pages:
            parts.append(page.extract_text() or "")
    return "\n".join(parts)


def _parse_docx(data: bytes) -> str:
    import docx

    document = docx.Document(BytesIO(data))
    parts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(parts)


def parse(filename: str, data: bytes) -> str:
    if len(data) > MAX_RESUME_BYTES:
        raise UnparseableResumeError("resume exceeds 5 MB")
    ext = Path(filename).suffix.lower()
    try:
        if ext == ".pdf":
            text = _parse_pdf(data)
        elif ext == ".docx":
            text = _parse_docx(data)
        else:
            raise UnparseableResumeError(f"unsupported file type: {ext}")
    except UnparseableResumeError:
        raise
    except Exception as exc:
        raise UnparseableResumeError("could not read the resume file") from exc
    if len(text.strip()) < MIN_TEXT_CHARS:
        raise UnparseableResumeError("could not extract enough text from the resume")
    return text
