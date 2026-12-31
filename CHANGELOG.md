# Changelog

## 0.2.0 — Security hardening and restricted test sandbox (unreleased)

- Added a disabled-by-default, rootless Docker pricing check for a single verified demo source file. Added per-run local authorization, resource checks, cleanup and execution history.
- Restricted Git operations and URLs, hardened descriptor-relative file reads and bounded subprocess output, HTTP responses and job admission.
- Added pattern-based secret redaction, stricter browser and request checks, and model-output isolation tests.
- Added a sandbox dashboard with explicit approval, progress, cancellation, escaped output and failure states. No imported project or patch execution is supported.
- Enforced the 82% backend coverage floor. See the [local verification record](docs/reviews/v0.2.0.md) for production limits and test scope.

## 0.1.0 — Core Investigation Engine (pre-release)

### Added

- Local Python project indexing with content hashes, Git snapshots, re-indexing and Ruff diagnostics.
- Interactive dependency graphs, impact paths, test recommendations and recent change inspection.
- Keyword and graph search, evidence-backed investigation records and JSON export.
- Optional local Ollama hypotheses and review-only unified diffs.
- Contribution reading plans, a static demo, backend tests and a Python 3.13 CI workflow.

### Limitations

Repository execution, patch validation, controlled counterfactual trials and test-driven bisection are pending. Local embeddings and FAISS still require live validation. See the [roadmap](ROADMAP.md).
