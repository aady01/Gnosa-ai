from __future__ import annotations

import pytest

from app.providers.storage.local import LocalStorage


async def test_put_get_delete(tmp_path) -> None:  # type: ignore[no-untyped-def]
    storage = LocalStorage(str(tmp_path))
    await storage.put("resumes/a/cv.pdf", b"data", "application/pdf")
    assert await storage.get("resumes/a/cv.pdf") == b"data"
    await storage.delete("resumes/a/cv.pdf")
    with pytest.raises(FileNotFoundError):
        await storage.get("resumes/a/cv.pdf")


@pytest.mark.parametrize("key", ["../escape", "/abs/path", "a/\x00b"])
async def test_rejects_unsafe_keys(tmp_path, key: str) -> None:  # type: ignore[no-untyped-def]
    storage = LocalStorage(str(tmp_path))
    with pytest.raises(ValueError):
        await storage.put(key, b"x", "text/plain")
