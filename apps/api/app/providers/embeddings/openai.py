import math
from collections.abc import Sequence

from openai import AsyncOpenAI, OpenAIError
from pydantic import SecretStr

from app.providers.embeddings.base import EmbeddingProvider, EmbeddingProviderError


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(
        self,
        api_key: SecretStr,
        model: str,
        dimensions: int,
        batch_size: int = 64,
        timeout_seconds: float = 30,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.dimensions = dimensions
        self.batch_size = batch_size
        self.timeout_seconds = timeout_seconds

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not isinstance(texts, list):
            raise TypeError("texts must be a list of strings")
        if any(not isinstance(text, str) for text in texts):
            raise TypeError("texts must contain only strings")
        if any(not text.strip() for text in texts):
            raise ValueError("Texts must not contain empty or whitespace-only values")
        if not texts:
            return []

        embeddings: list[list[float]] = []
        try:
            async with AsyncOpenAI(
                api_key=self.api_key.get_secret_value(),
                timeout=self.timeout_seconds,
                max_retries=0,
            ) as client:
                for start in range(0, len(texts), self.batch_size):
                    batch = texts[start : start + self.batch_size]
                    response = await client.embeddings.create(
                        model=self.model,
                        input=batch,
                        dimensions=self.dimensions,
                    )
                    embeddings.extend(self._parse_response(response, len(batch)))
        except OpenAIError:
            raise EmbeddingProviderError(
                "The OpenAI embedding request failed."
            ) from None

        return embeddings

    def _parse_response(
        self,
        response: object,
        expected_count: int,
    ) -> list[list[float]]:
        data = getattr(response, "data", None)
        if not isinstance(data, Sequence) or isinstance(data, (str, bytes)):
            raise EmbeddingProviderError("The OpenAI embedding response was malformed.")
        if len(data) != expected_count:
            raise EmbeddingProviderError(
                "The OpenAI embedding response had an unexpected result count."
            )

        try:
            indexed_embeddings = sorted(
                ((item.index, item.embedding) for item in data),
                key=lambda indexed: indexed[0],
            )
        except (AttributeError, TypeError):
            raise EmbeddingProviderError(
                "The OpenAI embedding response was malformed."
            ) from None

        if [index for index, _ in indexed_embeddings] != list(range(expected_count)):
            raise EmbeddingProviderError(
                "The OpenAI embedding response contained invalid item indexes."
            )

        vectors: list[list[float]] = []
        for _, vector in indexed_embeddings:
            if (
                not isinstance(vector, list)
                or len(vector) != self.dimensions
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    for value in vector
                )
            ):
                raise EmbeddingProviderError(
                    "The OpenAI embedding response contained an invalid vector."
                )
            vectors.append([float(value) for value in vector])

        return vectors
