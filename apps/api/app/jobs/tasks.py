import logging
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select

from app.db.session import get_session_factory
from app.jobs.config import job_app
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.modules.documents.chunk_persistence import (
    persist_embedded_document_chunks,
)
from app.modules.documents.chunking import chunk_text
from app.modules.documents.processing import extract_document_text
from app.modules.embeddings import create_embedding_service
from app.storage.factory import get_storage_provider

logger = logging.getLogger("nexusai.jobs")


@job_app.task(queue="default", retry=3)
async def demo_job(identifier: str) -> None:
    normalized_identifier = identifier.strip()

    if not normalized_identifier:
        raise ValueError("Job identifier must not be empty")

    logger.info("Demo job started: %s", normalized_identifier)
    logger.info("Demo job completed: %s", normalized_identifier)


@job_app.task(queue="default", retry=3)
async def process_document(document_id: str) -> None:
    parsed_document_id = UUID(document_id)
    db = get_session_factory()()

    try:
        document = db.scalar(
            select(Document).where(Document.id == parsed_document_id).with_for_update()
        )

        if document is None:
            raise ValueError("Document no longer exists")

        if document.status == "processing":
            logger.info(
                "Skipping duplicate document processing task",
                extra={"document_id": str(parsed_document_id)},
            )
            return

        if document.status == "completed":
            unembedded_chunk_id = db.scalar(
                select(DocumentChunk.id)
                .where(
                    DocumentChunk.document_id == parsed_document_id,
                    DocumentChunk.embedding.is_(None),
                )
                .limit(1)
            )
            if unembedded_chunk_id is None:
                logger.info(
                    "Skipping already-processed document",
                    extra={"document_id": str(parsed_document_id)},
                )
                return

        document.status = "processing"
        document.processing_error = None
        db.commit()

        try:
            file_content = get_storage_provider().download(document.storage_key)

            extracted_text = extract_document_text(
                document.file_extension,
                file_content,
            )

        except Exception:
            db.rollback()

            document = db.get(Document, parsed_document_id)

            if document is not None:
                document.status = "failed"
                document.processing_error = (
                    "Text extraction failed. Check that the file is readable "
                    "and not password-protected."
                )
                db.commit()

            logger.exception(
                "Document processing failed during extraction",
                extra={"document_id": str(parsed_document_id)},
            )

            raise

        document = db.get(Document, parsed_document_id)

        if document is None:
            raise ValueError("Document was removed during processing")

        try:
            chunks = chunk_text(extracted_text)
            embeddings = await create_embedding_service().embed_texts(chunks)
            chunk_count = persist_embedded_document_chunks(
                db=db,
                document_id=parsed_document_id,
                chunks=chunks,
                embeddings=embeddings,
            )

            document.extracted_text = extracted_text
            document.status = "completed"
            document.processing_error = None
            document.processed_at = datetime.now(UTC)

            db.commit()

        except Exception:
            db.rollback()

            document = db.get(Document, parsed_document_id)

            if document is not None:
                document.status = "failed"
                document.processing_error = (
                    "Document chunking, embedding, or persistence failed."
                )
                db.commit()

            logger.exception(
                "Document processing failed during chunk embedding or persistence",
                extra={"document_id": str(parsed_document_id)},
            )

            raise

        logger.info(
            "Document processing completed successfully",
            extra={
                "document_id": str(parsed_document_id),
                "chunk_count": chunk_count,
            },
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
