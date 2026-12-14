import math
from uuid import UUID

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.config import EMBEDDING_DIMENSIONS
from app.models.document_chunk import DocumentChunk
from app.modules.documents.chunking import chunk_text


def persist_document_chunks(
    db: Session,
    document_id: UUID,
    extracted_text: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> int:
    """
    Generate chunks and persist them for a document.

    Returns:
        The number of chunks created.
    """

    if not isinstance(extracted_text, str):
        raise TypeError("extracted_text must be a string")

    chunks = chunk_text(
        extracted_text,
        chunk_size=chunk_size,
        overlap=overlap,
    )

    return persist_document_chunk_records(
        db=db,
        document_id=document_id,
        chunks=chunks,
    )


def persist_embedded_document_chunks(
    db: Session,
    document_id: UUID,
    chunks: list[str],
    embeddings: list[list[float]],
) -> int:
    if len(chunks) != len(embeddings):
        raise ValueError("Each document chunk must have exactly one embedding")

    return persist_document_chunk_records(
        db=db,
        document_id=document_id,
        chunks=chunks,
        embeddings=embeddings,
    )


def persist_document_chunk_records(
    db: Session,
    document_id: UUID,
    chunks: list[str],
    embeddings: list[list[float]] | None = None,
) -> int:
    if embeddings is not None and len(chunks) != len(embeddings):
        raise ValueError("Each document chunk must have exactly one embedding")
    if embeddings is not None:
        if not chunks:
            raise ValueError(
                "At least one chunk is required when persisting embeddings"
            )
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            if not isinstance(chunk, str) or not chunk.strip():
                raise ValueError("Document chunks must contain non-whitespace text")
            if (
                not isinstance(embedding, list)
                or len(embedding) != EMBEDDING_DIMENSIONS
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    for value in embedding
                )
                or not any(embedding)
            ):
                raise ValueError("Each document chunk must have a valid embedding")

    # Remove previous chunks so reprocessing doesn't create duplicates.
    db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))

    chunk_records = [
        DocumentChunk(
            document_id=document_id,
            chunk_index=index,
            content=content,
            embedding=embeddings[index] if embeddings is not None else None,
        )
        for index, content in enumerate(chunks)
    ]

    db.add_all(chunk_records)

    # Send pending INSERT/DELETE statements to the DB transaction.
    # The caller is responsible for committing or rolling back.
    db.flush()

    return len(chunk_records)
