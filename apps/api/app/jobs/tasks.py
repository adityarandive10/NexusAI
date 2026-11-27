import logging
from datetime import UTC, datetime
from uuid import UUID

from app.db.session import get_session_factory
from app.jobs.config import job_app
from app.models.document import Document
from app.modules.documents.chunk_persistence import persist_document_chunks
from app.modules.documents.processing import extract_document_text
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
        document = db.get(Document, parsed_document_id)

        if document is None:
            raise ValueError("Document no longer exists")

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
            chunk_count = persist_document_chunks(
                db=db,
                document_id=parsed_document_id,
                extracted_text=extracted_text,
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
                document.processing_error = "Document chunking or persistence failed."
                db.commit()

            logger.exception(
                "Document processing failed during chunk persistence",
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
