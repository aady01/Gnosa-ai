from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps" / "api"))

from app.services.link_validator import validate  # noqa: E402
from app.services.taxonomy import load_resources  # noqa: E402


async def main() -> int:
    resources = load_resources()
    urls = [entry.url for entries in resources.values() for entry in entries]
    if not urls:
        print("resources.yaml is empty; nothing to check")
        return 0
    statuses = await validate(urls)
    failures = 0
    for url, status in statuses.items():
        mark = "ok" if status.ok else "FAIL"
        print(f"{mark} {status.status_code} {url}")
        if not status.ok:
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
