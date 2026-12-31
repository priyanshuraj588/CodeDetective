# Draft pull request

## Integrate evidence review, impact tracing and the restricted pricing comparison

Target main from feat/v1.0.0-project-completion, based on e0d8aa1. Recommend a development pre-release. This draft references open issues without closing them.

The branch connects source browsing, bounded interactive graphs, Git comparisons and review of competing explanations to the existing investigation record. It adds repository-local vector persistence, resource checks and per-operation consent for an authored pricing comparison. The application keeps repository source and model output outside the execution interface.

## Verification

- Baseline 86 tests at 90.67%. Final scripts/test.sh passed 93 tests at 91.18%. Repository-wide Ruff and formatting passed. Bandit reported no medium or high findings. pip check passed. pip-audit reported no known vulnerabilities in the two pinned lists with --no-deps. No container or OS vulnerability audit was performed.
- Two additional Chrome tests passed. They cover evidence cards, an empty workspace, demo indexing, source browsing, graph and impact rendering, offline investigation, comparisons, both downloads, disabled services and an authored two-commit Git history. Navigation checks covered 1440, 1280 and 390 pixel widths. See [screenshots](../screenshots/). These checks do not certify accessibility or every interaction.
- Fresh migration through aa18 and startup passed using separate data. The live loopback Qwen2.5-Coder 1.5B request returned a validated proposal and six source records in 15.8 seconds including API polling. The result remains a hypothesis. No demo code ran. See [offline timings](../benchmarks.md).
- Before upgrading, stop the existing instance and back up private storage. See [setup](../setup.md#upgrade-and-troubleshooting). For rollback restore the prior checkout and its matched backup separately.

## Remaining acceptance work

| Issue | Evidence in this branch | Remaining gate |
|---|---|---|
| #1 Restricted sandbox | File locks, journal, ownership checks and retry with mocked daemon failures | Separately approved live cancellation, pressure and recovery |
| #2 Proof Before Patch | Fixed before/after bytes, separate consent, disposable containers and mocked passing correction | Live comparison, second-stage failure matrix and revision-linked replay |
| #3 Counterfactual debugging | Static alternatives, supporting and contrary observations, test skeleton and diff | Repeated controlled interventions and flaky-case handling |
| #4 Git bisection | Static timeline, selected base comparison, blame and suggested manual plan | No authorized historical executable fixture set or automated search |
| #5 Embeddings | Persistent content cache, isolation and cascade tests with synthetic encoder | Trusted local snapshot, CPU dependencies, invalidation and live measurements |
| #6 FAISS | Optional flat inner-product search, direct dot-product fallback | Real FAISS parity, ties and timing |
| #7 Evaluation | Reproducible exact-name fixtures | Licensed public bug dataset and real ranking evaluation |
| #8 Security | Soft storage checks, parser subprocess limits, origin, symlink and redaction tests | Hard quotas, dependency hash locking, historical data handling and isolation review |
| #9 Performance | Indexes and measured 5/100-file workloads | Larger stress cases, pagination, query deadlines and regression thresholds |
| #10 Frontend | Navigation, filtering, accessible relationship list, real Chrome tests | Interrupted streams, full keyboard and accessibility audit, large graph stress |

No remote changes, new issues or live Docker tests are part of this review.
