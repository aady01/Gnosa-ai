from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.schemas.research import ExtractedRecord


@dataclass(frozen=True)
class FakePage:
    url: str
    title: str
    published_at: date | None
    queries: tuple[str, ...]
    records: tuple[ExtractedRecord, ...]
    body: str


def _parse(path_name: str, text: str) -> FakePage:
    import yaml

    if not text.startswith("---"):
        raise ValueError(f"missing front matter in {path_name}")
    _, front, body = text.split("---", 2)
    meta = yaml.safe_load(front) or {}
    records = tuple(ExtractedRecord.model_validate(r) for r in meta.get("records", []))
    published = meta.get("published_at")
    return FakePage(
        url=str(meta["url"]),
        title=str(meta["title"]),
        published_at=published,
        queries=tuple(str(q) for q in meta.get("queries", [])),
        records=records,
        body=body.strip(),
    )
