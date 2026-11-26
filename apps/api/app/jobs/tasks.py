import logging
from uuid import UUID

from app.jobs.config import job_app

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

    logger.info(
        "Document processing job received",
        extra={
            "document_id": str(parsed_document_id),
        },
    )

    # TODO: Implement extraction, chunking, embeddings
    # and vector indexing in the next phase.

    logger.info(
        "Document processing pipeline is not yet implemented",
        extra={
            "document_id": str(parsed_document_id),
        },
    )
