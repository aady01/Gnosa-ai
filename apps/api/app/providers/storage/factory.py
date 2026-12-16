from __future__ import annotations

from app.core.config import Settings
from app.providers.storage.base import StorageBackend
from app.providers.storage.local import LocalStorage
from app.providers.storage.s3 import S3Storage


def get_storage(settings: Settings) -> StorageBackend:
    if settings.storage_backend == "s3":
        return S3Storage()
    return LocalStorage(settings.storage_local_dir)
