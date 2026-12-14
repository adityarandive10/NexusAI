# NexusAI API background jobs

## PostgreSQL and pgvector

The local Compose stack provides PostgreSQL 16 from the `pgvector/pgvector:pg16`
image. The image includes pgvector's server-side extension files; the extension
must still be enabled in each target database. The init SQL enables it when a
database volume is first created, and the Alembic migration also runs
`CREATE EXTENSION IF NOT EXISTS vector` so an existing database can be upgraded.

The root `.env.example` uses development-only values and publishes PostgreSQL
only on `127.0.0.1:5433`. Copy it to the root `.env` only if you do not already
have one. In `apps/api/.env`, set `DATABASE_URL` to the same host port (the API
example uses `5433`). If you choose a different `POSTGRES_PORT`, update the API
URL to match. Do not put production credentials in these development files.

Install Docker Desktop and start it before using the development database. From
the repository root, run the startup check:

```powershell
.\scripts\dev-start.ps1
```

The script checks Docker Desktop and the selected Engine, confirms Compose maps
PostgreSQL to `127.0.0.1:5433`, starts only the PostgreSQL service, waits for its
health check, and verifies a real SQLAlchemy connection using the API's
`DATABASE_URL`. It does not remove containers or volumes. If the Engine is
unavailable, start Docker Desktop (for example, with `docker desktop start`),
wait for it to finish starting, and rerun the script. If it still cannot start,
check Docker Desktop's WSL 2/Linux engine settings.

To confirm pgvector is enabled after startup:

```powershell
docker compose exec postgres psql -U nexusai -d nexusai -c "SELECT extname FROM pg_extension WHERE extname = 'vector';"
```

From `apps/api`, apply application migrations and verify the vector column:

```powershell
uv sync --all-groups
uv run alembic upgrade heads
docker compose exec postgres psql -U nexusai -d nexusai -c "SELECT format_type(atttypid, atttypmod) FROM pg_attribute WHERE attrelid = 'document_chunks'::regclass AND attname = 'embedding' AND NOT attisdropped;"
```

The nullable `document_chunks.embedding` column uses 1536 dimensions to match
`text-embedding-3-small`. The document worker writes vectors as part of
processing, and the workspace semantic-search endpoint uses cosine distance.
There is deliberately no vector index yet; exact search is appropriate for the
current development corpus. Changing the embedding model requires re-embedding
existing documents; changing dimensions also requires a matching schema
migration.

PostgreSQL and MinIO use named Docker volumes. Stop services without deleting
their data with:

```powershell
docker compose stop
```

Do not pass `-v` to `docker compose down` unless you intentionally want to
delete the persistent volumes.

## Automatic local setup

From the repository root, run:

```powershell
pnpm setup:dev
```

The setup uses PostgreSQL on port `5433`, preserves existing database settings
and data, creates `apps/api/.env` if needed, and generates a development-only
authentication secret only when one is missing. It applies migrations and
creates the development user, organization, workspace, and membership
idempotently. It prints the workspace UUID but never prints the access token or
secret. Docker Desktop must be installed and running.

The Documents page also provides **Use local development connection**, which
calls `/api/v1/auth/development/config` to create or retrieve the same local
resources and connect automatically. That endpoint exists only when
`APP_ENV=development` and `DEV_AUTH_ENABLED=true`.

## Run the API locally

From the repository root, install the Python environment and start the local
PostgreSQL service:

```powershell
.\scripts\dev-start.ps1
Set-Location apps/api
uv sync --all-groups
if (!(Test-Path .env)) { Copy-Item .env.example .env }
uv run alembic upgrade heads
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Keep the API running in that terminal. In a second terminal, start the web app:

```powershell
Set-Location apps/web
if (!(Test-Path .env.local)) { Copy-Item .env.example .env.local }
pnpm dev
```

The web API client uses `NEXT_PUBLIC_API_URL` (default
`http://localhost:8000`). Set `CORS_ORIGINS` in `apps/api/.env` to the exact
origin serving the web app if it is not `http://localhost:3000` or
`http://127.0.0.1:3000`.

Protected API routes require a provisioned user and a valid OIDC bearer token.
Configure `OIDC_ISSUER`, `OIDC_AUDIENCE`, and `OIDC_JWKS_URI` together as
described in `apps/api/.env.example`; the Development Connection form does not
create a development authentication bypass. The local browser session saves a
token only after both `/api/v1/auth/me` and the selected workspace's document
list authorize successfully.

To process uploaded documents, configure `OPENAI_API_KEY` in `apps/api/.env`,
run migrations including the Procrastinate schema, and start a worker in
another `apps/api` terminal:

```powershell
uv run alembic upgrade heads
uv run python -m app.jobs.worker
```

Documents are stored under `storage_data` by default. The worker extracts text
from PDF, DOCX, and UTF-8 TXT files, chunks the extracted text, generates
OpenAI embeddings, and persists the chunks and vectors. `EMBEDDING_PROVIDER`
defaults to `openai`, and `EMBEDDING_MODEL` defaults to
`text-embedding-3-small`; `EMBEDDING_DIMENSIONS` must remain `1536` to match
the migrated vector column. `EMBEDDING_BATCH_SIZE` defaults to `64`, and
`EMBEDDING_TIMEOUT_SECONDS` defaults to `30`. Processing failures are recorded
on the document and raised for the configured Procrastinate retries. The
embedding API key is never returned to the frontend.

## Semantic search

The Documents page provides a workspace-scoped semantic search over completed
documents. The API endpoint is:

```text
POST /api/v1/workspaces/{workspace_id}/search
Authorization: Bearer <OIDC-or-development-token>
Content-Type: application/json
```

Example request:

```json
{
  "query": "What does the handbook say about parental leave?",
  "top_k": 5,
  "min_similarity": 0.3
}
```

`query` is required and limited to 8000 characters. `top_k` defaults to 5 and
must be between 1 and 50. `min_similarity` is optional and ranges from 0 to 1.
The response contains the matching chunk text and document metadata, ordered by
cosine distance; `similarity_score` is `1 - cosine_distance`.

The endpoint requires a workspace member role (admin, editor, or viewer). It
derives the organization from the authenticated membership and filters by
both organization and workspace, so a client-supplied workspace ID alone does
not grant access. Only completed documents with stored embeddings are
searchable. Invalid requests receive validation errors; missing embedding
configuration or provider failures return a service-unavailable response
without exposing provider credentials.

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

## Day 13 document ingestion reliability

The document worker processes a queued document in this order:

1. Lock and load the document row. Duplicate tasks skip documents already being
   processed; completed documents with chunks that all have embeddings are
   skipped.
2. Download the stored file, extract PDF, DOCX, or UTF-8 TXT text, normalize
   line endings and whitespace, and reject documents with no readable text.
3. Split text into character-based chunks (1000 characters by default) with
   150 characters of overlap. Natural paragraph, line, sentence, and word
   boundaries are preferred when available.
4. Generate embeddings and validate each vector's count, configured dimension,
   numeric finiteness, and non-zero content.
5. Delete old chunks and flush replacement chunks and vectors in the same
   database transaction that marks the document completed. A failed operation
   rolls back the replacement; the unique `(document_id, chunk_index)`
   constraint remains the final database-level duplicate guard.

The document task allows three total attempts with a 2-second exponential
backoff base. Embedding provider failures and SQLAlchemy operational/interface
connection errors are retried. Unsupported formats, encrypted or unreadable
documents, invalid embedding configuration, and database integrity errors are
not retried. Failures are stored as short generic messages and logs include
only the document identifier and exception type, not exception text, document
contents, or credentials.

When a completed document has a chunk without an embedding, or has no chunks,
the worker processes it again so incomplete vector data can be recovered.
Chunk replacement and the final completed status are atomic. The current local
storage interface does not classify storage exceptions as transient, so
storage failures are not automatically retried; add typed transient storage
errors when a storage backend can reliably distinguish temporary outages from
missing files and permanent access/configuration errors. A worker killed after
the initial `processing` status commit can leave a document in that state;
automated stale-processing leases/recovery are not yet implemented.

Scanned PDFs are not OCR'd. They fail as having no readable text unless their
PDF text layer contains extractable content.

Run the PostgreSQL ingestion integration check only against a configured,
migrated development/test database:

```powershell
$env:NEXUSAI_RUN_POSTGRES_INTEGRATION = "1"
uv run python -m pytest tests/integration/test_document_ingestion_postgres.py -v
```

The test uses a transaction that is rolled back; it does not reset a database
or remove persistent data. Unit tests do not emulate pgvector behavior.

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

Document completion means extraction, chunking, and embedding persistence
succeeded. Semantic search returns relevant passages; it does not generate an
AI answer or perform a separate vector-index lookup.
