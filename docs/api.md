# Local API

The machine-readable contract lives at /openapi.json. Use the same origin, JSON and the X-CodeDetective header with value 1 for writes. All paths below start with /api.

| Request | Purpose |
|---|---|
| GET /health | Database, model, approved paths and sandbox status |
| GET or POST /repositories | List indexes or queue ingestion with a source string |
| DELETE /repositories/{id} | Remove index, replays and managed clone |
| GET /repositories/{id}/graph | Symbols, relationships, history and diagnostics |
| GET /repositories/{id}/search?q=... | Ranked excerpts |
| GET /repositories/{id}/impact?target=...&depth=4 | Callers and suggested tests |
| GET /repositories/{id}/history?path=...&revision=... | File history, diff, definition changes and HEAD blame |
| POST /repositories/{id}/investigations | Queue an issue string with optional ai boolean |
| POST /repositories/{id}/navigate | Reading plan from issue text or GitHub issue URL |
| GET /jobs/{id}/events | SSE state transitions |
| GET or DELETE /jobs/{id} | Read or request cancellation |
| GET /repositories/{id}/replay | Saved investigations |
| GET /reports/{id}?download=true | Export JSON |

Queued requests return HTTP 202 with a job ID. Read the final result for the repository or investigation ID.

## Sandbox operations

| Request | Purpose |
| --- | --- |
| GET /sandbox/status | Enabled, rootless daemon and readiness state, pinned image, source digest and limits |
| GET /sandbox/runs | Latest 25 sandbox jobs with progress or recorded results |
| POST /sandbox/runs | Queue the fixed operation with explicit consent and one-time local approval |

All POST bodies must use application/json with Content-Length up to 65,536 bytes. Sandbox submission requires a matching Origin, X-CodeDetective set to 1 and exactly three fields. Use operation `pricing-regression`, approved boolean true and code from the [terminal approval workflow](setup.md#restricted-pricing-demo). Extra fields are rejected. A busy worker returns 409. Generate a fresh code after a rejected or interrupted attempt.

Use the standard jobs endpoints to monitor or cancel. A job with status done and outcome failed means the regression ran and the assertion failed. Infrastructure errors, cancellation, timeout and output_limit have separate statuses. Inspect cleanup independently. Health reports the opt-in setting. The sandbox status endpoint is authoritative for readiness.
