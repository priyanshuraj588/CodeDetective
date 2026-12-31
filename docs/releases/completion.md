# CodeDetective · v1.0.0-rc.1

Release candidate for local evaluation based on v0.2.0. This version is pending review.

## Changes

- Search indexed Python with SQLite, graph and Git evidence or optional CPU MiniLM and FAISS. Direct call expressions contribute a separate ranking channel.
- Trace callers and test recommendations, review alternatives, compare saved investigations and export JSON or Markdown.
- Reproduce the pricing failure, compare a pinned correction, check a fractional input or bisect a disposable five-commit Git fixture under separate rootless Docker approvals.
- Recover interrupted progress by polling. Reconcile journalled containers, check indexed content digests and reject legacy indexes until re-scanned.

## Installation and upgrade

On Linux with Python 3.13 and venv support, run `./scripts/setup.sh` from the repository root. For upgrades, first stop the instance being upgraded and back up its private storage. Alembic adds indexes and vector storage through revision aa18. **Compatibility change** — older indexes require a fresh scan under source policy 3. Historical reports remain historical.

Use [setup and migration](../setup.md) before upgrading. The isolated preview uses `./scripts/preview.sh` on port 8010. For the full demonstration follow the [README](../../README.md#investigate-the-included-example). The optional sandbox requires explicit opt-in.

## Verification and limits

Hybrid retrieval achieved 0.6429 mean Recall@5 and 0.6429 MRR@5 with 328.09 ms median retrieval time. Four of seven queries ranked a relevant result first. Both ambiguous Requests queries missed the top five. These seven queries cover only three fixes.

The core suite passed 122 tests with 95.31% coverage. Two Chrome and two real semantic checks also passed. See the [acceptance record](../reviews/completion.md) and [benchmark](../benchmarks.md). Hard host quotas, daemon-loss testing, cold-cache setup verification and broad accessibility testing remain open. This build is intended for local evaluation with trusted machine access.
