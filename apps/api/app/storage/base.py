from abc import ABC, abstractmethod


class StorageProvider(ABC):
    """Base interface for file storage providers."""

    @abstractmethod
    def upload(
        self,
        file_content: bytes,
        storage_key: str,
        content_type: str,
    ) -> None:
        """Store a file."""
        raise NotImplementedError

    @abstractmethod
    def download(self, storage_key: str) -> bytes:
        """Retrieve a stored file."""
        raise NotImplementedError

    @abstractmethod
    def delete(self, storage_key: str) -> None:
        """Delete a stored file."""
        raise NotImplementedError

    @abstractmethod
    def exists(self, storage_key: str) -> bool:
        """Check whether a file exists."""
        raise NotImplementedError
