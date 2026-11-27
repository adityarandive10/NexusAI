from uuid import UUID

from sqlalchemy import delete
from sqlalchemy.orm import Session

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

    # Remove previous chunks so reprocessing doesn't create duplicates.
    db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))

    chunk_records = [
        DocumentChunk(
            document_id=document_id,
            chunk_index=index,
            content=content,
        )
        for index, content in enumerate(chunks)
    ]

    db.add_all(chunk_records)

    # Send pending INSERT/DELETE statements to the DB transaction.
    # The caller is responsible for committing or rolling back.
    db.flush()

    return len(chunk_records)
