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

The sandbox API is independent of investigation and retrieval. It accepts only fixed pricing demo operations. A strict FastAPI schema, matched browser Origin and consumed local code gate entry to the shared worker. The application refuses a run while the worker is busy. A single lock protects queue admission and cancellation lookup. At most eight jobs can be pending, including the active job.

The executor checks the local rootless Docker CLI, builds a constant argument list, verifies demo bytes and passes the fixed program through stdin. The container has no checkout mount and no model connection. Docker output is bounded and the job result is saved to the existing jobs table. The sandbox reuses the jobs schema. The dashboard uses the same SSE and cancellation path as indexing and investigation.

The analysis service remains available without Docker or Ollama. Model text and patches have no route to an execution capability. See the [sandbox threat model](sandbox-security.md) for scope and the [security policy](../SECURITY.md) for host assumptions.

## Investigation and storage changes

The scan filter and definition extractor run in short-lived isolated Python interpreters. At most two run per process, with 192 MiB address space, two CPU seconds and four wall seconds per call. Symbol extraction rejects trees above 50,000 nodes or depth 100. Other operations including evidence projection, model validation, Git and path matching still consume host resources. Clone budgets are sampled and SQLite storage has no hard quota.

Retrieval adds a rank list for files touched by recent matching commit subjects. Optional local CPU encoding uses up to 4,000 sanitized characters per chunk. The vector table keys normalized embeddings by file row and a digest of model contents and sanitized input. File replacement or deletion cascades to those vectors. The current repository supplies the only candidates. FAISS builds an in-memory inner-product index from persistent vectors per query. Without FAISS the adapter uses a direct dot product. Missing encoders, capacity limits or a busy encoder leave other channels available. Use trusted local snapshots at immutable paths. The [evaluation](benchmarks.md) measured MiniLM on CPU. Larger encoders are untested.

The static review uses the leading verified location. Only matching pricing bytes enable the authored correction preview. General leads get isolation questions and a skeleton for manual editing. Replay projects saved evidence under the current redaction rules before either export. A successful sandbox run never upgrades a saved hypothesis automatically.

## Experimental evidence

A call expression in the issue adds an exact-name ranking channel for non-module definitions. This lets a directly named function compete with its test when their excerpts are semantically close. See [ranking](methodology.md). The browser reads archived evidence first and separately lists recent sandbox trials with a matching baseline digest. A trial carries its operation, inputs through the fixed harness, source digest and observed output. A matching digest alone cannot bind a run to a specific investigation.

Bisection builds a temporary bare Git repository with five deterministic commits using two verified blobs. The runner walks actual first-parent order in this linear history, checks both endpoints and tests midpoint revisions in new containers. It records the last passing and first failing IDs only for conclusive probes. Each probe validates the selected blob before selecting the pinned payload. No application or imported checkout is switched. On event stream loss the UI polls the existing job without replaying the original request.

## Final review workflow

The lifespan lock precedes interrupted-job recovery. Shutdown asks queued jobs to cancel and drains the serial worker before releasing the lock. Replay reads title and status from SQLite JSON, sanitizes before matching and paginates the summaries. Full report reads use the evidence projection shared with Markdown and JSON.

The static pricing timeline materializes the pinned blobs in temporary bare Git storage. It caches bounded comparison results without creating a checkout or invoking the runner. For ordinary Git projects, only a validated first-parent interval yields a midpoint. Review alternatives cite saved evidence and use reverse dependency traversal for per-target reach. Static results never authorize execution.
