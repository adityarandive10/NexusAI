from app.jobs.config import create_jobs_app
from app.jobs.tasks import demo_job


async def enqueue_demo_job(identifier: str) -> int:
    enqueue_app = create_jobs_app()
    async with enqueue_app.open_async():
        return await enqueue_app.configure_task(
            name=demo_job.name,
            queue="default",
        ).defer_async(identifier=identifier)
