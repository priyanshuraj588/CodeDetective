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
