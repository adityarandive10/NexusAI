from app.jobs.config import create_jobs_app
from app.jobs.tasks import demo_job, process_document


async def enqueue_demo_job(identifier: str) -> int:
    """
    Enqueue the existing Day 5 demo job.

    Preserved for backward compatibility with the existing
    Day 5 implementation and tests.
    """
    enqueue_app = create_jobs_app()

    async with enqueue_app.open_async():
        return await enqueue_app.configure_task(
            name=demo_job.name,
            queue="default",
        ).defer_async(
            identifier=identifier,
        )


async def enqueue_document_processing(
    document_id: str,
) -> int:
    """
    Enqueue a document processing job.
    """
    enqueue_app = create_jobs_app()

    async with enqueue_app.open_async():
        return await enqueue_app.configure_task(
            name=process_document.name,
            queue="default",
        ).defer_async(
            document_id=document_id,
        )
