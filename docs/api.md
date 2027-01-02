# Local API

The machine-readable contract lives at /openapi.json. Use the same origin, JSON and the X-CodeDetective header with value 1 for writes. All paths below start with /api.

| Request | Purpose |
|---|---|
| GET /health | Database, model, approved paths and sandbox status |
| GET or POST /repositories | List indexes or queue ingestion with a source string |
| DELETE /repositories/{id} | Remove index, replays and managed clone |
| GET /repositories/{id}/source?path=... | Exact indexed path, sanitized body, digest and revision |
| GET /repositories/{id}/graph | Symbols, relationships, history and diagnostics |
| GET /repositories/{id}/search?q=...&mode=hybrid | Ranked excerpts |
| GET /repositories/{id}/impact?target=...&depth=4 | Callers and suggested tests |
| GET /repositories/{id}/history?path=...&revision=...&base=... | File history, diff, definition changes and HEAD blame |
| POST /repositories/{id}/investigations | Queue an issue string with optional ai boolean |
| POST /repositories/{id}/navigate | Reading plan from issue text or GitHub issue URL |
| GET /jobs/{id}/events | SSE state transitions |
| GET or DELETE /jobs/{id} | Read or request cancellation |
| GET /repositories/{id}/replay | Saved investigations |
| GET /reports/{id}/markdown | Download a Markdown projection of the redacted report |
| GET /reports/{id}?download=true | Export JSON |

Queued requests return HTTP 202 with a job ID. Read the final result for the repository or investigation ID.

## Sandbox operations

| Request | Purpose |
| --- | --- |
| GET /sandbox/status | Enabled, rootless daemon and readiness state, pinned image, source digest and limits |
| GET /sandbox/runs | Latest 25 sandbox jobs with progress or recorded results |
| POST /sandbox/runs | Queue the fixed operation with explicit consent and one-time local approval |

All POST bodies must use application/json with Content-Length up to 65,536 bytes. Sandbox submission requires a matching Origin, X-CodeDetective set to 1 and exactly three fields. Use one operation from `pricing-regression`, `pricing-comparison`, `pricing-counterfactual` and `pricing-bisect` with the corresponding terminal code, approved boolean true and code from the [terminal approval workflow](setup.md#restricted-pricing-demo). Extra fields are rejected. A busy worker returns 409. Generate a fresh code after a rejected or interrupted attempt.

Use the standard jobs endpoints to monitor or cancel. A job with status done and outcome failed means the regression ran and the assertion failed. Infrastructure errors, cancellation, timeout and output_limit have separate statuses. Inspect cleanup independently. Health reports the opt-in setting. The sandbox status endpoint is authoritative for readiness.

## Source and evidence integrity

Repository metadata includes `source_policy` and `scan_diagnostics` with a path or placeholder, action and reason. A graph with `reindex_required` needs a new scan. Re-indexing replaces the active index without changing saved reports.

`GET /reports/{id}` and its download variant return the same evidence records. Integrity version 1 uses the following fields.

| Fields | Meaning |
| --- | --- |
| `repository_id`, `commit_hash`, `file_path`, `symbol_id`, `start_line`, `end_line` | Repository and Git revision or folder snapshot, with inclusive source coordinates |
| `snapshot_verification_status` | Whether the quoted lines were checked against the indexed snapshot |
| `original_verification_status` | `verified` for an original excerpt checked during investigation, `recorded` for consistent historical verification metadata, `unavailable` for already masked input, `unverified` for insufficient evidence or `failed` for a failed check |
| `redacted`, `displayed_verification_status`, `verification_status` | Altered citations are marked redacted. Only an unchanged verified citation receives the compatibility label `verified source` |
| `displayed_content_hash`, `content_hash` | SHA-256 of the exact UTF-8 `source_excerpt` string after JSON decoding |
| `original_content_hash` | Present as a digest only for an unchanged, verified or historically recorded excerpt. Otherwise null |

These checks establish consistency with stored evidence. They cannot authenticate a modified database or prove the diagnosis.

History accepts only full revision IDs in the indexed file timeline. Omitting base uses the selected revision’s first parent. Search hits expose repository ID, commit hash, channels and a digest of the full sanitized chunk. Excerpts can be shorter. Reports carry separate displayed-content hashes. New reports include a review object when evidence exists. In comparison jobs the top-level outcome refers to the baseline. Read comparison and after separately.

Search modes are `keyword`, `semantic` and the default `hybrid`. A missing encoder returns HTTP 400 for a semantic-only request. Hybrid keeps available channels. Health reports model configuration and FAISS installation, while the hit channels show actual participation. The named channel matches an explicit call expression. Source policy 3 requires a refresh of prior indexes.

The counterfactual result includes prediction, comparison and after. Successful fixture bisection returns outcome `localized`, candidate, last_good and probes with individual revisions and cleanup. An unusable endpoint or infrastructure failure does not establish a candidate. Job streams expose progress and cancellation remains available through DELETE. The dashboard falls back to GET polling on stream loss.

## Review navigation

- `GET /api/repositories/{id}/replay` accepts `limit` (1–100, default 50), `offset` and optional `q`. Search uses only the sanitized 100-character title, status and report ID. Unfiltered responses include `X-Total-Count`.
- File history accepts `base` and `revision` from indexed history. The optional `review_plan.midpoint` is a first-parent suggestion within 50 steps. Endpoints are user judgments and no code executes.
- `GET /api/demo/history` accepts only revision IDs in the five-commit pricing fixture. Its temporary bare Git history is separate from imported projects.
- Search results distinguish the full symbol digest from `displayed_content_hash` on the returned 2,500-character excerpt. Check `truncated` before comparing.
- New report alternatives include a citation, target, static reach, suggested tests and prediction status. The Markdown export includes redaction and verification states, the proposal and a test sketch where available.
