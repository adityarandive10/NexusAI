import asyncio
import logging

import procrastinate
import pytest
from procrastinate import testing

from app.jobs.config import create_jobs_app, job_app, postgres_conninfo
from app.jobs.enqueue import enqueue_demo_job


def test_postgres_conninfo_removes_sqlalchemy_driver_suffix():
    conninfo = postgres_conninfo(
        "postgresql+psycopg://user:password@localhost:5432/nexusai"
    )

    assert conninfo == "postgresql://user:password@localhost:5432/nexusai"


def test_postgres_conninfo_rejects_non_postgresql_urls():
    with pytest.raises(ValueError, match="require a PostgreSQL"):
        postgres_conninfo("sqlite:///nexusai.db")


def test_jobs_app_uses_the_configured_postgresql_url():
    app = create_jobs_app("postgresql+psycopg://user:password@localhost:5432/nexusai")

    assert isinstance(app.connector, procrastinate.PsycopgConnector)


def test_demo_job_can_be_enqueued_and_executed_without_postgres(caplog, monkeypatch):
    connector = testing.InMemoryConnector()
    caplog.set_level(logging.INFO, logger="nexusai.jobs")

    monkeypatch.setattr(
        "app.jobs.enqueue.create_jobs_app",
        lambda: procrastinate.App(connector=connector),
    )

    with job_app.replace_connector(connector):

        async def enqueue_both() -> list[int]:
            return await asyncio.gather(
                enqueue_demo_job(" demo-123 "),
                enqueue_demo_job(" demo-456 "),
            )

        job_ids = asyncio.run(enqueue_both())
        assert all(job_id in connector.jobs for job_id in job_ids)
        assert all(
            connector.jobs[job_id]["queue_name"] == "default" for job_id in job_ids
        )

        job_app.run_worker(wait=False, install_signal_handlers=False)

    assert all(connector.jobs[job_id]["status"] == "succeeded" for job_id in job_ids)
    assert "Demo job started: demo-123" in caplog.text
    assert "Demo job completed: demo-123" in caplog.text
    assert "Demo job started: demo-456" in caplog.text
    assert "Demo job completed: demo-456" in caplog.text


def test_demo_job_failure_uses_configured_retries(monkeypatch):
    connector = testing.InMemoryConnector()
    monkeypatch.setattr(
        "app.jobs.enqueue.create_jobs_app",
        lambda: procrastinate.App(connector=connector),
    )

    with job_app.replace_connector(connector):
        job_id = asyncio.run(enqueue_demo_job(" "))
        job_app.run_worker(wait=False, install_signal_handlers=False)

    assert connector.jobs[job_id]["status"] == "failed"
    assert connector.jobs[job_id]["attempts"] == 4


def test_worker_entry_point_imports_and_surfaces_startup_errors(monkeypatch):
    from app.jobs import worker

    def fail_to_start():
        raise RuntimeError("worker startup failed")

    monkeypatch.setattr(worker, "configure_logging", lambda: None)
    monkeypatch.setattr(worker.job_app, "run_worker", fail_to_start)

    with pytest.raises(RuntimeError, match="worker startup failed"):
        worker.main()
