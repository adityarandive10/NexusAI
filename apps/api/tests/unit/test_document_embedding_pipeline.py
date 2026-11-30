from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.core.config import EMBEDDING_DIMENSIONS
from app.jobs import tasks
from app.providers.embeddings.base import EmbeddingProviderError


class FakeEmbeddingService:
    def __init__(self, *, failure: Exception | None = None):
        self.failure = failure
        self.received_texts = None

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self.received_texts = texts
        if self.failure is not None:
            raise self.failure
        return [[0.25] * EMBEDDING_DIMENSIONS for _ in texts]


def install_pipeline_fakes(monkeypatch, db, embedding_service):
    document_id = db.document.id
    monkeypatch.setattr(tasks, "get_session_factory", lambda: lambda: db)
    monkeypatch.setattr(
        tasks,
        "get_storage_provider",
        lambda: SimpleNamespace(download=lambda _key: b"stored file"),
    )
    monkeypatch.setattr(
        tasks,
        "extract_document_text",
        lambda _extension, _content: "A short document for semantic search.",
    )
    monkeypatch.setattr(
        tasks,
        "create_embedding_service",
        lambda: embedding_service,
    )
    db.scalar.return_value = db.document
    db.get.return_value = db.document
    return document_id


def create_database(document_status: str = "queued"):
    document = SimpleNamespace(
        id=uuid4(),
        status=document_status,
        processing_error=None,
        storage_key="workspace/document.txt",
        file_extension=".txt",
        extracted_text=None,
        processed_at=None,
    )
    db = MagicMock()
    db.document = document
    return db


@pytest.mark.asyncio
async def test_document_task_embeds_chunks_and_commits_them_as_completed(
    monkeypatch,
):
    db = create_database()
    embeddings = FakeEmbeddingService()
    document_id = install_pipeline_fakes(monkeypatch, db, embeddings)

    await tasks.process_document.func(str(document_id))

    chunks = db.add_all.call_args.args[0]
    assert embeddings.received_texts == [chunks[0].content]
    assert len(chunks) == 1
    assert len(chunks[0].embedding) == EMBEDDING_DIMENSIONS
    assert db.document.status == "completed"
    assert db.document.processing_error is None
    assert db.document.extracted_text == "A short document for semantic search."
    assert db.commit.call_count == 2


@pytest.mark.asyncio
async def test_document_task_marks_embedding_failure_and_reraises_for_retry(
    monkeypatch,
):
    db = create_database()
    provider_error = EmbeddingProviderError("provider unavailable")
    embeddings = FakeEmbeddingService(failure=provider_error)
    document_id = install_pipeline_fakes(monkeypatch, db, embeddings)

    with pytest.raises(EmbeddingProviderError):
        await tasks.process_document.func(str(document_id))

    assert db.document.status == "failed"
    assert db.document.processing_error == (
        "Document chunking, embedding, or persistence failed."
    )
    db.add_all.assert_not_called()
    assert db.commit.call_count == 2


@pytest.mark.asyncio
async def test_document_task_skips_duplicate_processing(monkeypatch):
    db = create_database(document_status="processing")
    embeddings = FakeEmbeddingService()
    document_id = install_pipeline_fakes(monkeypatch, db, embeddings)

    await tasks.process_document.func(str(document_id))

    assert embeddings.received_texts is None
    db.commit.assert_not_called()


@pytest.mark.asyncio
async def test_document_task_skips_completed_documents_with_vectors(monkeypatch):
    db = create_database(document_status="completed")
    embeddings = FakeEmbeddingService()
    document_id = install_pipeline_fakes(monkeypatch, db, embeddings)
    db.scalar.side_effect = [db.document, None]

    await tasks.process_document.func(str(document_id))

    assert embeddings.received_texts is None
    db.commit.assert_not_called()
    assert db.scalar.call_count == 2
