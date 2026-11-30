from abc import ABC, abstractmethod


class EmbeddingError(Exception):
    """Base error for embedding configuration, provider, and response failures."""


class EmbeddingConfigurationError(EmbeddingError, ValueError):
    """The configured embedding provider cannot be used."""


class EmbeddingProviderError(EmbeddingError):
    """The embedding provider request failed or returned invalid data."""


class EmbeddingProvider(ABC):
    @abstractmethod
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of texts."""
        raise NotImplementedError
