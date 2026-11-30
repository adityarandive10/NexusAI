from pydantic import SecretStr

from app.providers.embeddings.base import EmbeddingProvider


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(
        self,
        api_key: SecretStr,
        model: str,
    ) -> None:
        self.api_key = api_key
        self.model = model

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError("Embedding generation will be implemented in Part 3")