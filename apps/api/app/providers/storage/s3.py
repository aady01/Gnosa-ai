from __future__ import annotations


class S3Storage:
    """Placeholder for an S3 backend."""

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        raise NotImplementedError("PHASE-later: S3 storage")

    async def get(self, key: str) -> bytes:
        raise NotImplementedError("PHASE-later: S3 storage")

    async def delete(self, key: str) -> None:
        raise NotImplementedError("PHASE-later: S3 storage")
