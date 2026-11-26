from functools import lru_cache

from app.core.config import get_settings
from app.storage.base import StorageProvider
from app.storage.local import LocalStorageProvider


@lru_cache
def get_storage_provider() -> StorageProvider:
    """Return the configured storage provider."""

    settings = get_settings()

    if settings.storage_backend == "local":
        return LocalStorageProvider(
            storage_dir=settings.storage_local_dir,
        )

    raise ValueError(f"Unsupported storage backend: {settings.storage_backend}")
