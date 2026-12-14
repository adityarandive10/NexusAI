from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.core.config import EMBEDDING_DIMENSIONS
from app.modules.documents.chunk_persistence import (
    persist_document_chunks,
    persist_embedded_document_chunks,
)


def test_persist_document_chunks_creates_chunks():
    db = MagicMock()
    document_id = uuid4()

    text = "NexusAI is a document intelligence platform. " * 20

    count = persist_document_chunks(
        db=db,
        document_id=document_id,
        extracted_text=text,
        chunk_size=200,
        overlap=30,
    )

    assert count > 0
    db.execute.assert_called_once()
    db.add_all.assert_called_once()
    db.flush.assert_called_once()


def test_persist_document_chunks_empty_text():
    db = MagicMock()
    document_id = uuid4()

    count = persist_document_chunks(
        db=db,
        document_id=document_id,
        extracted_text="",
    )

    assert count == 0
    db.execute.assert_called_once()
    db.add_all.assert_called_once_with([])
    db.flush.assert_called_once()


def test_persistence_does_not_commit():
    db = MagicMock()

    persist_document_chunks(
        db=db,
        document_id=uuid4(),
        extracted_text="Test document content.",
    )

    db.commit.assert_not_called()


def test_persistence_reprocessing_deletes_previous_chunks():
    db = MagicMock()

    persist_document_chunks(
        db=db,
        document_id=uuid4(),
        extracted_text="Replacement text.",
    )

    delete_statement = db.execute.call_args.args[0]
    assert "DELETE" in str(delete_statement)


def test_chunk_indexes_are_sequential():
    db = MagicMock()

    persist_document_chunks(
        db=db,
        document_id=uuid4(),
        extracted_text="A" * 2500,
        chunk_size=500,
        overlap=100,
    )

    saved_chunks = db.add_all.call_args.args[0]

    indexes = [chunk.chunk_index for chunk in saved_chunks]

    assert indexes == list(range(len(indexes)))


def test_chunks_belong_to_correct_document():
    db = MagicMock()
    document_id = uuid4()

    persist_document_chunks(
        db=db,
        document_id=document_id,
        extracted_text="A" * 2500,
        chunk_size=500,
        overlap=100,
    )

    saved_chunks = db.add_all.call_args.args[0]

    assert all(chunk.document_id == document_id for chunk in saved_chunks)


def test_persist_embedded_document_chunks_stores_vectors_with_chunk_records():
    db = MagicMock()
    document_id = uuid4()
    chunks = ["first chunk", "second chunk"]
    embeddings = [
        [0.1] * EMBEDDING_DIMENSIONS,
        [0.2] * EMBEDDING_DIMENSIONS,
    ]

    count = persist_embedded_document_chunks(
        db=db,
        document_id=document_id,
        chunks=chunks,
        embeddings=embeddings,
    )

    records = db.add_all.call_args.args[0]
    assert count == 2
    assert [record.content for record in records] == chunks
    assert [record.embedding for record in records] == embeddings
    assert all(record.document_id == document_id for record in records)


def test_persist_embedded_document_chunks_rejects_mismatched_results():
    db = MagicMock()

    with pytest.raises(ValueError, match="exactly one embedding"):
        persist_embedded_document_chunks(
            db=db,
            document_id=uuid4(),
            chunks=["first chunk", "second chunk"],
            embeddings=[[0.1] * EMBEDDING_DIMENSIONS],
        )

    db.execute.assert_not_called()
    db.add_all.assert_not_called()


@pytest.mark.parametrize(
    "embedding",
    [
        [],
        [0.0] * EMBEDDING_DIMENSIONS,
        [float("nan")] * EMBEDDING_DIMENSIONS,
        [float("inf")] * EMBEDDING_DIMENSIONS,
        [True] * EMBEDDING_DIMENSIONS,
        [0.1] * (EMBEDDING_DIMENSIONS - 1),
    ],
)
def test_persist_embedded_document_chunks_rejects_invalid_vectors(embedding):
    db = MagicMock()

    with pytest.raises(ValueError, match="valid embedding"):
        persist_embedded_document_chunks(
            db=db,
            document_id=uuid4(),
            chunks=["valid content"],
            embeddings=[embedding],
        )

    db.execute.assert_not_called()
    db.add_all.assert_not_called()


def test_persist_embedded_document_chunks_rejects_empty_results():
    db = MagicMock()

    with pytest.raises(ValueError, match="At least one chunk"):
        persist_embedded_document_chunks(
            db=db,
            document_id=uuid4(),
            chunks=[],
            embeddings=[],
        )

    db.execute.assert_not_called()
    db.add_all.assert_not_called()
