import logging

from app.core.logging import configure_logging
from app.jobs import tasks
from app.jobs.config import job_app

logger = logging.getLogger("nexusai.jobs.worker")


def main() -> None:
    configure_logging()
    logger.info(
        "Starting NexusAI background worker with tasks from %s",
        tasks.__name__,
    )
    job_app.run_worker()


if __name__ == "__main__":
    main()
