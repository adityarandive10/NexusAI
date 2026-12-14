import os
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import EMBEDDING_DIMENSIONS
from app.db.session import get_engine
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.organization import Organization
from app.models.user import User
from app.models.workspace import Workspace
from app.modules.documents.chunk_persistence import (
    persist_embedded_document_chunks,
)

pytestmark = pytest.mark.skipif(
    os.getenv("NEXUSAI_RUN_POSTGRES_INTEGRATION") != "1",
    reason="Set NEXUSAI_RUN_POSTGRES_INTEGRATION=1 to use PostgreSQL",
)


def test_postgres_chunk_replacement_constraints_vectors_and_rollback():
    engine = get_engine()
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")

    try:
        organization = Organization(
            name="Ingestion integration organization",
            slug=f"ingestion-{uuid4()}",
            is_active=True,
        )
        user = User(
            email=f"ingestion-{uuid4()}@example.test",
            full_name="Ingestion integration user",
            is_active=True,
        )
        session.add_all([organization, user])
        session.flush()

        workspace = Workspace(
            organization_id=organization.id,
            name="Ingestion integration workspace",
            slug=f"ingestion-{uuid4()}",
            is_active=True,
        )
        session.add(workspace)
        session.flush()

        document = Document(
            organization_id=organization.id,
            workspace_id=workspace.id,
            uploaded_by=user.id,
            original_filename="ingestion.txt",
            file_extension=".txt",
            content_type="text/plain",
            size_bytes=1,
            storage_key=f"integration/{uuid4()}.txt",
            status="completed",
        )
        session.add(document)
        session.flush()

        vector = [0.25] * EMBEDDING_DIMENSIONS
        persist_embedded_document_chunks(
            db=session,
            document_id=document.id,
            chunks=["first", "second", "third"],
            embeddings=[vector, vector, vector],
        )
        session.commit()

        original_chunks = session.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document.id)
            .order_by(DocumentChunk.chunk_index)
        ).all()
        assert [chunk.chunk_index for chunk in original_chunks] == [0, 1, 2]
        assert all(chunk.document_id == document.id for chunk in original_chunks)
        assert all(
            len(chunk.embedding) == EMBEDDING_DIMENSIONS for chunk in original_chunks
        )

        persist_embedded_document_chunks(
            db=session,
            document_id=document.id,
            chunks=["replacement"],
            embeddings=[vector],
        )
        session.flush()
        replaced_chunks = session.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document.id)
            .order_by(DocumentChunk.chunk_index)
        ).all()
        assert [(chunk.chunk_index, chunk.content) for chunk in replaced_chunks] == [
            (0, "replacement")
        ]

        session.rollback()
        restored_chunks = session.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document.id)
            .order_by(DocumentChunk.chunk_index)
        ).all()
        assert [(chunk.chunk_index, chunk.content) for chunk in restored_chunks] == [
            (0, "first"),
            (1, "second"),
            (2, "third"),
        ]

        with pytest.raises(IntegrityError), session.begin_nested():
            persist_embedded_document_chunks(
                db=session,
                document_id=document.id,
                chunks=["failed replacement"],
                embeddings=[vector],
            )
            session.add(
                DocumentChunk(
                    document_id=document.id,
                    chunk_index=0,
                    content="duplicate index",
                    embedding=vector,
                )
            )
            session.flush()

        after_failed_replacement = session.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document.id)
            .order_by(DocumentChunk.chunk_index)
        ).all()
        assert [
            (chunk.chunk_index, chunk.content) for chunk in after_failed_replacement
        ] == [(0, "first"), (1, "second"), (2, "third")]

    finally:
        session.close()
        transaction.rollback()
        connection.close()
