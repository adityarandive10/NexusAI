import logging

from app.jobs.config import job_app

logger = logging.getLogger("nexusai.jobs")


@job_app.task(queue="default", retry=3)
async def demo_job(identifier: str) -> None:
    normalized_identifier = identifier.strip()
    if not normalized_identifier:
        raise ValueError("Job identifier must not be empty")

    logger.info("Demo job started: %s", normalized_identifier)
    logger.info("Demo job completed: %s", normalized_identifier)
