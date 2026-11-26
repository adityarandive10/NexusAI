# NexusAI API background jobs

## What background jobs do

Some work takes too long to do during an API request. The API should save a
small job description and return; a separate worker can then do the longer
work. This keeps requests responsive and lets workers be restarted or scaled
separately from the API.

NexusAI uses [Procrastinate](https://procrastinate.readthedocs.io/), a Python
task queue that stores pending jobs in PostgreSQL. PostgreSQL is already part
of this project, so we do not need to operate Redis or Kafka just to queue
early workloads.

```text
FastAPI API
    |
    | enqueue a task and its arguments
    v
PostgreSQL (durable job queue)
    |
    | worker claims a job
    v
Background worker
    |
    v
Run the task and record its state
```

The API and worker are separate processes. API code enqueues jobs through
`app.jobs.enqueue`; it does not run task functions itself. The worker imports
the task definitions and executes them.

## Configuration and database setup

The job queue reuses the existing `DATABASE_URL`; there is no second database
setting to keep in sync. The SQLAlchemy URL
`postgresql+psycopg://...` is converted to the PostgreSQL DSN expected by
Procrastinate's psycopg connector. PostgreSQL 13 or newer is required; the
repository's PostgreSQL 16 Compose image is compatible.

From `apps/api`, synchronize the environment after pulling dependency changes:

```powershell
uv sync --all-groups
```

Set `DATABASE_URL` in `apps/api/.env` as described in the root setup guide.
The API database user needs permission to create and update Procrastinate's
tables when applying migrations, and normal read/write access while running.

Apply the application's and Procrastinate's Alembic migrations from
`apps/api`:

```powershell
uv run alembic upgrade heads
```

Do this before starting the API enqueue path or a worker. Procrastinate stores
its schema migrations alongside the installed package; Alembic tracks them
alongside the NexusAI migrations.

## Start the worker

From `apps/api`, run:

```powershell
uv run python -m app.jobs.worker
```

The worker listens to Procrastinate's `default` queue. Startup or database
errors are allowed to fail the process visibly. Procrastinate supports
graceful signal shutdown on Unix-like systems and waits for active jobs.
Procrastinate documents a Windows signal-handling limitation: Ctrl+C or
SIGTERM may halt active jobs abruptly. Use Windows for development; run the
worker on a Unix-like host for production workloads that need graceful
shutdown.

## Enqueueing a job

Application code can call the async enqueue service from an async context:

```python
from app.jobs.enqueue import enqueue_demo_job

job_id = await enqueue_demo_job("document-123")
```

The returned ID identifies the persisted queue record. The demo task trims the
identifier and logs when it starts and completes. It does not process a real
document and there is intentionally no public demo endpoint.
Pass small identifiers and metadata as job arguments; keep document contents in
object storage or PostgreSQL rather than copying large payloads into the queue.

The enqueue helper creates a short-lived queue app for each enqueue, avoiding
shared-pool lifecycle conflicts between concurrent calls. Importing the API or
running unit tests does not require PostgreSQL. If a high-throughput API route
is added later, manage a long-lived queue connection in the API lifespan to
avoid opening a pool for each enqueue.

## Reliability notes

- Jobs and their arguments are stored in PostgreSQL, so they survive normal
  API and worker restarts.
- The demo task has three retries after an exception. Procrastinate records
  attempts and supports graceful shutdown; it does not promise exactly-once
  execution. A process killed abruptly can require stalled-job recovery.
- Task code that changes application data must be idempotent: a retry should
  not create duplicate effects. Use a stable document/job identifier and
  enforce uniqueness in the application database.
- This helper inserts into the queue separately from any future document
  transaction. If a document row and its job must be committed atomically,
  add an outbox or a shared database transaction before relying on that
  workflow in production.
- Do not log database URLs or credentials. Queue and worker configuration is
  derived from `DATABASE_URL` without logging it.

## Tests

The regular unit tests use Procrastinate's in-memory connector. They test URL
configuration, task enqueueing/execution, and the worker entry point without a
live PostgreSQL server:

```powershell
uv run --no-sync python -m pytest tests/unit/test_jobs.py
```

Database-backed queue integration tests, if added later, require PostgreSQL
with the migrations applied. The current unit tests do not verify a live
PostgreSQL connection or production deployment behavior.

## Future document processing

Document extraction, cleaning, chunking, embedding generation, vector writes,
and indexing should become separate tasks or workflow stages later. This task
only establishes the queue, worker, and enqueueing foundation.
