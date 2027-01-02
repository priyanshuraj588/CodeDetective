# CodeDetective v1.0.0-rc.1 verification

## Proposed PR · Complete local investigation, retrieval and restricted pricing review

Target main from feat/v1.0.0-final-completion. This review references #1–10 without closing them. The published baseline is e0d8aa1.

The implementation connects source browsing and static impact analysis with model-assisted investigation, replay and export. It adds model-content cache invalidation, offline CPU retrieval, explicit call ranking, digest checks, nested credential filtering and serialized maintenance. Four restricted pricing operations share the original isolation policy and one-time approval boundary.

## Acceptance checklist

| Criterion | Result and evidence |
|---|---|
| Backend | 129 passed in each environment with 95.12% statement coverage in .venv. The publication rerun passed 129 with 95.22%. The starting branch at 7661476 passed 122 at 95.47%. |
| Browser | Two additional Chrome tests passed, including interrupted events with a single submission, keyboard search, graph rendering, history, comparison and exports. |
| Responsive interface | Navigation and overflow checks at widths 1440, 1280, 820 and 390 passed. Live semantic search and report history were also exercised at these widths. No full accessibility certification. |
| Local AI | Qwen2.5-Coder 1.5B returned a validated proposal with six records in 23.04 s. Citation checks establish source provenance only. |
| Semantic search | Two opt-in live tests passed. Checked real encoder reuse, one-file invalidation, cascade deletion, FAISS versus NumPy and ties. |
| Docker and resources | Earlier approved rootless Docker 29.10.2 checks covered actual enforcement settings, eight trial cleanups, a shortened timeout and idempotent reconciliation. Host transfer and storage limits remain soft. No live pressure or daemon-loss drill. Final container ID binding and conflict handling were mock-tested only. |
| Git bisection | Four real probes located the first failing commit in a five-revision disposable Git fixture. Imported history is read-only. |
| Counterfactual | The tested input change predicted and observed 199.9. A separate pinned correction observed 180 after baseline 190. No arbitrary execution. |
| Security | Ruff and formatting passed. Bandit at medium and high severity reported no findings. pip check passed in both environments. pip-audit reported no known advisories for the development list including runtime pins and the optional list using upstream torch 2.16.0 for its CPU build. OS, browser libraries and container images were outside this audit. |
| Migrations | Fresh schema and populated 5f3cbd34d74b to aa18 upgrade, repeated upgrade, SQLite integrity and preview foreign-key checks passed. |
| Benchmarks | [Seven public defect queries](../benchmarks.md#public-defect-evaluation) evaluated all three modes. Reproduction requires pinned source archives. |
| Publication | Restricted pre-release. See GitHub Actions and the release page for the published revision. |

## Remaining gates by issue

- #1 and #8 cover disruptive recovery testing, stronger host quotas, wheel lock portability and security review before broadening execution.
- #2, #3 and #4 cover controlled alternatives beyond the pinned demo, repeated trials, revision-specific experiment archives and more general historical testing. Replay links the latest matching sandbox records separately from archived reports.
- #5 and #6 have live CPU evidence for one model and platform. Additional configurations remain unverified.
- #7 needs a larger independent dataset. #9 and #10 need large-project stress testing and broader assistive technology testing.

## Review and rollback

Review the [security boundary](../sandbox-security.md), [real screenshots](../screenshots/) and [release notes](../releases/completion.md). Before upgrading an existing installation, stop its server and back up private storage. Restore a matched checkout and backup separately for rollback. Policy 3 requires re-indexing. Existing reports remain historical.

## Acceptance criteria by issue

All ten issues were open at the initial review. See GitHub for current states. The columns follow the four checkboxes of each [original issue](../issues.md) in order. These are progress summaries for review. No issue state changes are proposed automatically.

- **V** means implemented and verified with direct evidence, automated tests or document inspection.
- **M** means implemented and mock-tested for the current path.
- **U** means implemented but unverified under the requested conditions.
- **R** means restricted to a narrower documented scope.
- **D** means deferred. **B** means blocked by an external prerequisite.

| Issue | 1 | 2 | 3 | 4 | Progress and outstanding work |
|---|---|---|---|---|---|
| #1 Restricted runner | V | M | M | M | Prior Debian rootless and Compose checks are recorded. The final ID checks, one-use authorization, isolation plan, cancellation and cleanup have mock coverage. Live pressure and daemon-loss tests need separate approval. |
| #2 Proof Before Patch | R | R | R | M | Only the authored pricing pair has comparable runs. The UI checks structure and displays separate outcomes. Arbitrary diffs and immutable experiment archives remain outside scope. The checkout remains read-only. |
| #3 Counterfactuals | V | R | R | R | Both predictions show support and challenges. Earlier separate paired experiments covered fractional input and correction. Replay links matching runs by source digest. Repeated trials, flakiness classification and experiment binding remain open. |
| #4 Bisection | R | R | R | V | Five deterministic Git revisions and bounded approved probes only. Endpoints and inconclusive outcomes are checked. No arbitrary revision execution or general skip handling. Static comparisons preserve HEAD and worktree. |
| #5 Embeddings | V | V | V | V | Pinned CPU stack, shape, normalization, repeatability, real cache reuse and source invalidation passed. Model changes and unavailable paths have synthetic coverage. See [measurements](../benchmarks.md). |
| #6 FAISS | V | V | V | V | Live NumPy comparison and ties passed. Empty, cross-repository and missing FAISS cases use controlled tests. Ranking changes, versions, tolerances and timings are documented. |
| #7 Benchmark | V | V | D | V | The published comparison includes keyword, semantic and hybrid modes. A separate graph-only measurement remains deferred. Seven queries on three checked pre-fix archives include license, revision and expected symbols. No upstream tests ran. Results are local and the sample is small. |
| #8 Hardening | V | R | V | V | Trust boundaries, reporting process, parser limits, redaction, origin and path tests are documented. Git transfer and storage monitoring remain sampled. No secure erasure claim. |
| #9 Performance | R | V | R | V | Authored 5 and 100 file cases include peak RSS, indexing, retrieval and graph construction. The smoke check passed. Large workloads, full graph response profiling and controlled repeated comparisons remain deferred. |
| #10 Frontend | R | V | V | V | Browser checks cover empty and interrupted states, filters, a bounded relationship list, keyboard search, responsive navigation, unavailable models and exports. Accessible table semantics and assistive technology testing remain outstanding. |

## Publication decision

Recommend **v1.0.0-rc.1** for local evaluation. No mandatory offline demonstration blocker was observed. Broader execution and an unrestricted stable release remain blocked by unverified live failure paths, host resource containment limits and incomplete experimental validation. Public GitHub import, issue #8 retrieval and history were checked against the public CodeDetective repository using temporary storage. Static analysis found 212 symbols and 2,154 edges. No imported code ran.
