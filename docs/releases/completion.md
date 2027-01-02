# CodeDetective · v1.0.0-rc.1

Release candidate for local evaluation based on v0.2.0. Suitable for portfolio demonstrations on a trusted local machine. Execution is restricted.

## Changes

- Search indexed Python with SQLite, graph and Git evidence or optional CPU MiniLM and FAISS. Direct call expressions contribute a separate ranking channel.
- Trace callers and test recommendations, review alternatives, compare saved investigations and export JSON or Markdown.
- Reproduce the pricing failure, compare a pinned correction, check a fractional input or bisect a disposable five-commit Git fixture under separate rootless Docker approvals.
- Recover interrupted progress by polling. Reconcile journalled containers, check indexed content digests and reject legacy indexes until re-scanned.

- Follow the guided pricing walkthrough, explore the synthetic Git timeline without execution and review first-parent midpoint suggestions. Filter dependencies, commits and saved investigations. Compare alternative impact and test recommendations, then copy a test sketch for review.
- Enforce one server per storage directory, restrict execution and cleanup to validated Docker IDs and check normalized vectors before ranking. Add SHA-256 wheel locks for Linux x86-64 CPython 3.13.

## Installation and upgrade

On Linux with Python 3.13 and venv support, run `./scripts/setup.sh` from the repository root. For upgrades, first stop the instance being upgraded and back up its private storage. Alembic adds indexes and vector storage through revision aa18. **Compatibility change** — older indexes require a fresh scan under source policy 3. Historical reports remain historical.

Use [setup and migration](../setup.md) before upgrading. Re-indexing does not securely erase previously stored data. Keep backups, existing reports and caches private. The isolated preview uses `./scripts/preview.sh` on port 8010. For the full demonstration follow the [README](../../README.md#investigate-the-included-example). The optional sandbox requires explicit opt-in.

## Verification and limits

Hybrid retrieval achieved 0.6429 mean Recall@5 and 0.6429 MRR@5 with 316.91 ms median retrieval time. Four of seven queries ranked a relevant result first. Both ambiguous Requests queries missed the top five. These seven queries cover only three fixes.

The core suite passed 129 tests with 95.22% coverage. Two Chrome and two real semantic checks also passed. See the [acceptance record](../reviews/completion.md) and [benchmark](../benchmarks.md). Hard host quotas, daemon-loss testing, cold-cache setup verification and broad accessibility testing remain open. This build is intended for local evaluation with trusted machine access. Current Docker identity checks have mock coverage only. The sandbox defaults to disabled and never executes imported projects or model-generated commands. No new live Docker run was performed during final verification.
