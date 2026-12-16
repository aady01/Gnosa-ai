from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ALIASES_PATH = Path(__file__).resolve().parents[1] / "data" / "company_aliases.yaml"
_SUFFIXES = {"inc", "llc", "ltd", "pvt", "corp", "co", "company", "limited"}


@lru_cache(maxsize=1)
def _aliases() -> dict[str, str]:
    data: dict[str, Any] = yaml.safe_load(ALIASES_PATH.read_text(encoding="utf-8")) or {}
    raw: dict[str, str] = data.get("aliases", {})
    return {str(k).strip().lower(): str(v).strip().lower() for k, v in raw.items()}


def normalize(name: str) -> str:
    raw = name.strip().lower()
    cleaned = re.sub(r"[,\s]+(inc|llc|ltd|pvt|corp|co|company|limited)\.?$", "", raw)
    for candidate in (raw, cleaned):
        if candidate in _aliases():
            return _aliases()[candidate]

    tokens = [t for t in re.split(r"[^a-z0-9]+", cleaned) if t and t not in _SUFFIXES]
    core = " ".join(tokens)
    for candidate in (core, core.replace(" ", "")):
        if candidate in _aliases():
            return _aliases()[candidate]
    return core
