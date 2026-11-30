from types import SimpleNamespace

import pytest
from pydantic import SecretStr

import app.modules.embeddings.factory as embedding_factory
from app.core.config import EMBEDDING_DIMENSIONS
from app.modules.embeddings.service import EmbeddingService
from app.providers.embeddings.base import EmbeddingProvider
from app.providers.embeddings.openai import OpenAIEmbeddingProvider


class FakeEmbeddingProvider(EmbeddingProvider):
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[0.1] * EMBEDDING_DIMENSIONS for _ in texts]


@pytest.mark.asyncio
async def test_embedding_service_embed_texts():
    provider = FakeEmbeddingProvider()
    service = EmbeddingService(provider)

    result = await service.embed_texts(["hello", "world"])

    assert result == [[0.1] * EMBEDDING_DIMENSIONS for _ in range(2)]


@pytest.mark.asyncio
async def test_embedding_service_embed_text():
    provider = FakeEmbeddingProvider()
    service = EmbeddingService(provider)

    result = await service.embed_text("hello")

    assert result == [0.1] * EMBEDDING_DIMENSIONS


@pytest.mark.asyncio
async def test_embedding_service_empty_input():
    provider = FakeEmbeddingProvider()
    service = EmbeddingService(provider)

    result = await service.embed_texts([])

    assert result == []


@pytest.mark.asyncio
async def test_embedding_service_rejects_blank_text():
    provider = FakeEmbeddingProvider()
    service = EmbeddingService(provider)

    with pytest.raises(ValueError, match="empty or whitespace"):
        await service.embed_texts(["hello", "   "])


def test_openai_provider_initialization():
    provider = OpenAIEmbeddingProvider(
        api_key=SecretStr("test-key"),
        model="text-embedding-3-small",
        dimensions=EMBEDDING_DIMENSIONS,
    )

    assert provider.model == "text-embedding-3-small"
    assert isinstance(provider.api_key, SecretStr)


def test_factory_creates_openai_provider(monkeypatch):
    fake_settings = SimpleNamespace(
        embedding_provider="openai",
        embedding_model="text-embedding-3-small",
        embedding_dimensions=EMBEDDING_DIMENSIONS,
        embedding_batch_size=64,
        embedding_timeout_seconds=30,
        openai_api_key=SecretStr("test-key"),
    )

    monkeypatch.setattr(
        embedding_factory,
        "get_settings",
        lambda: fake_settings,
    )

    provider = embedding_factory.create_embedding_provider()

    assert isinstance(provider, OpenAIEmbeddingProvider)
    assert provider.model == "text-embedding-3-small"


def test_factory_requires_openai_api_key(monkeypatch):
    fake_settings = SimpleNamespace(
        embedding_provider="openai",
        embedding_model="text-embedding-3-small",
        embedding_dimensions=EMBEDDING_DIMENSIONS,
        embedding_batch_size=64,
        embedding_timeout_seconds=30,
        openai_api_key=None,
    )

    monkeypatch.setattr(
        embedding_factory,
        "get_settings",
        lambda: fake_settings,
    )

    with pytest.raises(ValueError, match="OPENAI_API_KEY is required"):
        embedding_factory.create_embedding_provider()


def test_factory_rejects_unsupported_provider(monkeypatch):
    fake_settings = SimpleNamespace(
        embedding_provider="unsupported",
        embedding_model="some-model",
        embedding_dimensions=EMBEDDING_DIMENSIONS,
        embedding_batch_size=64,
        embedding_timeout_seconds=30,
        openai_api_key=SecretStr("test-key"),
    )

    monkeypatch.setattr(
        embedding_factory,
        "get_settings",
        lambda: fake_settings,
    )

    with pytest.raises(ValueError, match="Unsupported embedding provider"):
        embedding_factory.create_embedding_provider()
