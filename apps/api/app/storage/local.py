from pathlib import Path

from app.storage.base import StorageProvider


class LocalStorageProvider(StorageProvider):
    """Store files on the local filesystem."""

    def __init__(self, storage_dir: str = "storage_data") -> None:
        self.storage_dir = Path(storage_dir).resolve()
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _get_path(self, storage_key: str) -> Path:
        """Convert a storage key into a safe local path."""

        file_path = (self.storage_dir / storage_key).resolve()

        if not file_path.is_relative_to(self.storage_dir):
            raise ValueError("Invalid storage key")

        return file_path

    def upload(
        self,
        file_content: bytes,
        storage_key: str,
        content_type: str,
    ) -> None:
        file_path = self._get_path(storage_key)

        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(file_content)

    def download(self, storage_key: str) -> bytes:
        file_path = self._get_path(storage_key)

        if not file_path.exists():
            raise FileNotFoundError(storage_key)

        return file_path.read_bytes()

    def delete(self, storage_key: str) -> None:
        file_path = self._get_path(storage_key)

        if file_path.exists():
            file_path.unlink()

    def exists(self, storage_key: str) -> bool:
        file_path = self._get_path(storage_key)

        return file_path.is_file()
