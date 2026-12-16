from __future__ import annotations

import asyncio
from pathlib import Path


def _safe_key(key: str) -> Path:
    if "\x00" in key:
        raise ValueError("storage key contains a NUL byte")
    if key.startswith(("/", "\\")) or (len(key) > 1 and key[1] == ":"):
        raise ValueError(f"unsafe storage key: {key}")
    path = Path(key)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"unsafe storage key: {key}")
    return path


class LocalStorage:
    def __init__(self, base_dir: str) -> None:
        self._base = Path(base_dir)

    def _path(self, key: str) -> Path:
        return self._base / _safe_key(key)

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        await asyncio.to_thread(path.write_bytes, data)

    async def get(self, key: str) -> bytes:
        path = self._path(key)
        return await asyncio.to_thread(path.read_bytes)

    async def delete(self, key: str) -> None:
        path = self._path(key)

        def _remove() -> None:
            if path.exists():
                path.unlink()

        await asyncio.to_thread(_remove)
