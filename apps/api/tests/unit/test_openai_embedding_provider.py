from types import SimpleNamespace
from typing import ClassVar

import pytest
from openai import OpenAIError
from pydantic import SecretStr

import app.providers.embeddings.openai as openai_provider_module
from app.providers.embeddings.base import EmbeddingProviderError
from app.providers.embeddings.openai import OpenAIEmbeddingProvider


class FakeEmbeddingsEndpoint:
    def __init__(self, *, failure: Exception | None = None, malformed=False):
        self.failure = failure
        self.malformed = malformed
        self.calls = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.failure is not None:
            raise self.failure
        if self.malformed:
            return SimpleNamespace(data=[SimpleNamespace(index=0)])

        data = [
            SimpleNamespace(index=index, embedding=[float(index + 1)] * 3)
            for index in range(len(kwargs["input"]))
        ]
        return SimpleNamespace(data=list(reversed(data)))


class FakeAsyncOpenAI:
    instances: ClassVar[list["FakeAsyncOpenAI"]] = []
    failure = None
    malformed = False

    def __init__(self, *, api_key, timeout, max_retries):
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.embeddings = FakeEmbeddingsEndpoint(
            failure=type(self).failure,
            malformed=type(self).malformed,
        )
        self.closed = False
        type(self).instances.append(self)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        self.closed = True


@pytest.fixture(autouse=True)
def reset_fake_client(monkeypatch):
    FakeAsyncOpenAI.instances = []
    FakeAsyncOpenAI.failure = None
    FakeAsyncOpenAI.malformed = False
    monkeypatch.setattr(
        openai_provider_module,
        "AsyncOpenAI",
        FakeAsyncOpenAI,
    )


def create_provider(*, batch_size: int = 2) -> OpenAIEmbeddingProvider:
    return OpenAIEmbeddingProvider(
        api_key=SecretStr("test-key"),
        model="text-embedding-3-small",
        dimensions=3,
        batch_size=batch_size,
        timeout_seconds=4,
    )


@pytest.mark.asyncio
async def test_openai_provider_batches_requests_and_restores_input_order():
    provider = create_provider(batch_size=2)

    result = await provider.embed_texts(["first", "second", "third"])

    assert result == [
        [1.0, 1.0, 1.0],
        [2.0, 2.0, 2.0],
        [1.0, 1.0, 1.0],
    ]
    client = FakeAsyncOpenAI.instances[0]
    assert len(FakeAsyncOpenAI.instances) == 1
    assert [len(call["input"]) for call in client.embeddings.calls] == [2, 1]
    assert all(
        call["model"] == "text-embedding-3-small" for call in client.embeddings.calls
    )
    assert all(call["dimensions"] == 3 for call in client.embeddings.calls)
    assert client.timeout == 4
    assert client.max_retries == 0
    assert client.closed is True


@pytest.mark.asyncio
async def test_openai_provider_returns_empty_without_opening_a_client():
    result = await create_provider().embed_texts([])

    assert result == []
    assert FakeAsyncOpenAI.instances == []


@pytest.mark.asyncio
async def test_openai_provider_rejects_invalid_input_before_request():
    with pytest.raises(TypeError, match="only strings"):
        await create_provider().embed_texts(["valid", None])

    assert FakeAsyncOpenAI.instances == []


@pytest.mark.asyncio
async def test_openai_provider_sanitizes_sdk_failures():
    FakeAsyncOpenAI.failure = OpenAIError("sensitive provider detail")

    with pytest.raises(EmbeddingProviderError, match="request failed") as error:
        await create_provider().embed_texts(["text"])

    assert "sensitive provider detail" not in str(error.value)


@pytest.mark.asyncio
async def test_openai_provider_rejects_malformed_response():
    FakeAsyncOpenAI.malformed = True

    with pytest.raises(EmbeddingProviderError, match="malformed"):
        await create_provider().embed_texts(["text"])
