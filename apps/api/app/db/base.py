from abc import ABC, abstractmethod

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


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


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
