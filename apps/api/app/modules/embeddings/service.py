from app.core.config import get_settings
from app.providers.embeddings.base import EmbeddingProvider


class EmbeddingService:
    def __init__(self, provider: EmbeddingProvider) -> None:
        self.provider = provider
        self.dimensions = get_settings().embedding_dimensions

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        if any(not text.strip() for text in texts):
            raise ValueError("Texts must not contain empty or whitespace-only values")

        embeddings = await self.provider.embed_texts(texts)
        if len(embeddings) != len(texts):
            raise ValueError("Embedding provider returned an unexpected result count")
        if any(len(embedding) != self.dimensions for embedding in embeddings):
            raise ValueError(
                "Embedding provider returned a vector with an unexpected dimension "
                f"(expected {self.dimensions})"
            )
        return embeddings

    async def embed_text(self, text: str) -> list[float]:
        embeddings = await self.embed_texts([text])

        if len(embeddings) != 1:
            raise ValueError("Embedding provider returned an unexpected result count")

        return embeddings[0]
