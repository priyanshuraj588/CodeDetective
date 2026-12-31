# Consolidated local pull request draft

## Verify local semantic search, fault localization and restricted pricing experiments

Target main from feat/v1.0.0-project-completion. This draft references #1–10 without closing them. The published baseline is e0d8aa1. No changes were submitted remotely.

The implementation connects source browsing and static impact analysis with model-assisted investigation, replay and export. It adds model-content cache invalidation, offline CPU retrieval, explicit call ranking, digest checks, nested credential filtering and serialized maintenance. Four restricted pricing operations share the original isolation policy and one-time approval boundary.

## Acceptance checklist

| Criterion | Result and evidence |
|---|---|
| Backend | 122 passed with 95.42% coverage in .venv. The same 122 passed in .venv-semantic. Baseline rerun at 171add8 was 93 at 91.06%. |
| Browser | Two additional Chrome tests passed, including interrupted events with a single submission, keyboard search, graph rendering, history, comparison and exports. |
| Responsive interface | Navigation and overflow checks at widths 1440, 1280, 820 and 390 passed. Live semantic search and report history were also exercised at these widths. No full accessibility certification. |
| Local AI | Qwen2.5-Coder 1.5B returned a validated proposal with six records in 20.95 s. Citation checks establish source provenance only. |
| Semantic search | Two opt-in live tests passed. Checked real encoder reuse, one-file invalidation, cascade deletion, FAISS versus NumPy and ties. |
| Docker and resources | Rootless Docker 29.10.2 checked actual enforcement settings, eight trial cleanups, a shortened timeout and idempotent reconciliation. Host transfer and storage limits remain soft. No live pressure or daemon-loss drill. |
| Git bisection | Four real probes located the first failing commit in a five-revision disposable Git fixture. Imported history is read-only. |
| Counterfactual | The tested input change predicted and observed 199.9. A separate pinned correction observed 180 after baseline 190. No arbitrary execution. |
| Security | Ruff and formatting passed. Bandit at medium and high severity reported no findings. pip check passed in both environments. pip-audit reported no known advisories for the development list including runtime pins and the optional list using upstream torch 2.16.0 for its CPU build. OS, browser libraries and container images were outside this audit. |
| Migrations | Fresh schema and populated 5f3cbd34d74b to aa18 upgrade, repeated upgrade, SQLite integrity and preview foreign-key checks passed. |
| Benchmarks | [Seven public defect queries](../benchmarks.md#public-defect-evaluation) evaluated all three modes. Reproduction requires pinned source archives. |
| Publication | Local release candidate only. No push, merge, release tag or issue changes. |

## Remaining gates by issue

- #1 and #8 cover disruptive recovery testing, stronger host quotas, dependency artifact locking and security review before broadening execution.
- #2, #3 and #4 cover controlled alternatives beyond the pinned demo, repeated trials, revision-specific experiment archives and more general historical testing. Replay links the latest matching sandbox records separately from archived reports.
- #5 and #6 have live CPU evidence for one model and platform. Additional configurations remain unverified.
- #7 needs a larger independent dataset. #9 and #10 need large-project stress testing and broader assistive technology testing.

## Review and rollback

Review the [security boundary](../sandbox-security.md), [real screenshots](../screenshots/) and [release notes](../releases/completion.md). Before upgrading an existing installation, stop its server and back up private storage. Restore a matched checkout and backup separately for rollback. Policy 3 requires re-indexing. Existing reports remain historical.
