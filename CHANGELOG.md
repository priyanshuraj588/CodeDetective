# Changelog

## [v1.0.0-rc.1](docs/releases/completion.md) · restricted release candidate

- Enforce a single service per data directory and use full Docker create IDs for attached execution and cleanup. Interrupted creates require journal and label checks. Lock 97 dependency pins to wheel hashes on the tested platform.
- Add a six-step pricing walkthrough, static Git interval review, relationship filters, per-alternative impact summaries and searchable replay. Check normalized vectors before ranking and report exact displayed search hashes.
- Add source browsing, neighborhood graphs, impact classes, revision comparisons, static alternatives, replay comparison and Markdown downloads.
- Add conditional vector persistence, history ranking and repository indexes. See [migration instructions](docs/setup.md#upgrade-and-troubleshooting).
- Isolate ingestion parsers, check storage and journal restricted demo runs. Live checks covered the comparison, fractional input, fixture bisection, timeout and reconciliation of an unstarted container.
- Add CPU semantic setup, model content invalidation, retrieval mode selection, call-name ranking and a reproducible public defect benchmark.
- Require re-indexing under source policy 3. Verify snapshot digests on reads and fall back to job polling after interrupted progress streams.

## 0.2.0 — Security hardening and restricted test sandbox (restricted pre-release)

- Added a disabled-by-default, rootless Docker pricing check for a single verified demo source file. Added per-run local authorization, resource checks, cleanup and execution history.
- Restricted Git operations and URLs, hardened descriptor-relative file reads and bounded subprocess output, HTTP responses and job admission.
- Added pattern-based secret redaction, stricter browser and request checks, and model-output isolation tests.
- Added a sandbox dashboard with explicit approval, progress, cancellation, escaped output and failure states. No imported project or patch execution is supported.
- Fixed B1 by masking credential literals before indexing and preserving ordinary Python lookups, dependency edges and source lines. Filtering decisions appear in Overview.
- Fixed B2 by separating original and displayed verification. Replay and export identify redacted excerpts and hash their displayed text.
- All 86 tests passed on the approved revision. Local coverage was 90.67%, branch CI 90.93% and PR CI 90.80%. The floor remains 82%.
- [Back up and re-index existing repositories](docs/releases/v0.2.0.md#upgrade-from-v010). Previously stored sensitive data is not automatically securely erased.

## 0.1.0 — Core Investigation Engine (pre-release)

### Added

- Local Python project indexing with content hashes, Git snapshots, re-indexing and Ruff diagnostics.
- Interactive dependency graphs, impact paths, test recommendations and recent change inspection.
- Keyword and graph search, evidence-backed investigation records and JSON export.
- Optional local Ollama hypotheses and review-only unified diffs.
- Contribution reading plans, a static demo, backend tests and a Python 3.13 CI workflow.

### Limitations

Repository execution, patch validation, controlled counterfactual trials and test-driven bisection are pending. Local embeddings and FAISS still require live validation. See the [roadmap](ROADMAP.md).
