# Architecture

CodeDetective is a single FastAPI process with a static browser client. It serves REST endpoints, streams job progress with Server-Sent Events and stores durable state in SQLite. See the [component diagram](../README.md#architecture) and [API contract](api.md).

## From repository to index

1. The API validates the source against exact approved directories or a public GitHub URL. A single in-process worker serializes indexing and investigation jobs to limit memory and concurrent writes.
2. The ingestion layer reads committed Git blobs or eligible folder files. It masks sensitive literals and comments, hashes the sanitized files, reuses unchanged parse results and feeds Python source to AST and Ruff without importing it.
3. The resolver builds typed edges between symbols. The indexer updates changed FTS5 records and rebuilds cross-file edges in a transaction. SQLAlchemy manages records and Alembic owns schema changes.
4. NetworkX traversals use resolved edges for caller paths. The graph view also reports unresolved relationships. Runtime dispatch can invalidate static assumptions.

## From symptom to replay

LangGraph retrieves matches, optionally expands a sparse query once, traces impact, inspects recent history and ranks leads. [Methodology](methodology.md) describes the scoring rules. An explicit AI request sends bounded excerpts and issue text through HTTPX to local Ollama. Invalid model output leaves the deterministic findings available.

Reports retain the submitted description, source excerpts, settings, actions, findings and optional diff. Revision manifests contain hashes. The full indexed source reflects the current snapshot. Replay applies the same evidence integrity projection as JSON export and cannot reconstruct a complete historical checkout. Model reasoning traces are never stored.

## Operational boundaries

Run a single Uvicorn worker. The queue is in memory and job state is in SQLite. Cancellation and the 180-second deadline take effect at progress checkpoints. Restarting marks stale jobs interrupted. Re-submit work after a restart.

## Sandbox boundary

The sandbox API is independent of investigation and retrieval. It accepts only a fixed demo operation. A strict FastAPI schema, matched browser Origin and consumed local code gate entry to the shared worker. The application refuses a run while the worker is busy. A single lock protects queue admission and cancellation lookup. At most eight jobs can be pending, including the active job.

The executor checks the local rootless Docker CLI, builds a constant argument list, verifies demo bytes and passes the fixed program through stdin. The container has no checkout mount and no model connection. Docker output is bounded and the job result is saved to the existing jobs table. No schema migration is needed. The dashboard uses the same SSE and cancellation path as indexing and investigation.

The analysis service remains available without Docker or Ollama. Model text and patches have no route to an execution capability. See the [sandbox threat model](sandbox-security.md) for scope and the [security policy](../SECURITY.md) for host assumptions.
