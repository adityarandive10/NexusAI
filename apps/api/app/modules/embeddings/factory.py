from app.core.config import get_settings
from app.providers.embeddings.base import (
    EmbeddingConfigurationError,
    EmbeddingProvider,
)
from app.providers.embeddings.openai import OpenAIEmbeddingProvider


def create_embedding_provider() -> EmbeddingProvider:
    settings = get_settings()

    if settings.embedding_provider == "openai":
        if settings.openai_api_key is None:
            raise EmbeddingConfigurationError(
                "OPENAI_API_KEY is required for OpenAI embeddings"
            )

        return OpenAIEmbeddingProvider(
            api_key=settings.openai_api_key,
            model=settings.embedding_model,
            dimensions=settings.embedding_dimensions,
            batch_size=settings.embedding_batch_size,
            timeout_seconds=settings.embedding_timeout_seconds,
        )

    raise EmbeddingConfigurationError(
        f"Unsupported embedding provider: {settings.embedding_provider}"
    )
