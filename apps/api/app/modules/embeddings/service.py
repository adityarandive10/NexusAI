import math

from app.core.config import get_settings
from app.providers.embeddings.base import EmbeddingProvider, EmbeddingProviderError


class EmbeddingService:
    def __init__(self, provider: EmbeddingProvider) -> None:
        self.provider = provider
        self.dimensions = get_settings().embedding_dimensions

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not isinstance(texts, list):
            raise TypeError("texts must be a list of strings")
        if any(not isinstance(text, str) for text in texts):
            raise TypeError("texts must contain only strings")
        if not texts:
            return []

        if any(not text.strip() for text in texts):
            raise ValueError("Texts must not contain empty or whitespace-only values")

        embeddings = await self.provider.embed_texts(texts)
        if not isinstance(embeddings, list) or len(embeddings) != len(texts):
            raise EmbeddingProviderError(
                "Embedding provider returned an unexpected result count."
            )

        validated_embeddings: list[list[float]] = []
        for embedding in embeddings:
            if (
                not isinstance(embedding, list)
                or len(embedding) != self.dimensions
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    for value in embedding
                )
                or not any(embedding)
            ):
                raise EmbeddingProviderError(
                    "Embedding provider returned an invalid vector."
                )
            validated_embeddings.append([float(value) for value in embedding])

        return validated_embeddings

    async def embed_text(self, text: str) -> list[float]:
        embeddings = await self.embed_texts([text])

        if len(embeddings) != 1:
            raise ValueError("Embedding provider returned an unexpected result count")

        return embeddings[0]
