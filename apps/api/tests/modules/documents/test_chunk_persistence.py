from unittest.mock import MagicMock
from uuid import uuid4

from app.modules.documents.chunk_persistence import (
    persist_document_chunks,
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
