# Roadmap

The published v0.1.0 pre-release established static analysis and investigation replay. The v0.2.0 restricted pre-release adds a restricted, hash-pinned pricing demo, authorization and hardening. See the [release notes](docs/releases/v0.2.0.md) for verified and outstanding checks.

## Proposed v0.3.0 focus

Prioritize resource isolation and failure recovery. Keep execution demo-only. Track live cancellation and resource pressure, daemon-loss recovery, orphan reconciliation and multi-worker authorization in #1. Track hard quotas, parser isolation, dependency artifact hash locking and handling of historical sensitive data in #8. Live testing requires separate approval.

| Priority | Remaining milestone | Prerequisites |
| --- | --- | --- |
| P0 | [Security hardening](https://github.com/priyanshuraj588/CodeDetective/issues/8) | Hard transfer and disk quotas, parser isolation review, private reporting workflow |
| P0 | [Restricted runner](https://github.com/priyanshuraj588/CodeDetective/issues/1) | Live failure-path tests under separate approval, orphan reconciliation and isolation review before expanding scope |
| P1 | Proof Before Patch and automated Git bisection | A reviewed execution boundary and reproducible regression cases |
| P1 | Counterfactual debugging | Comparable baseline and patch runs |
| P1 | Verify embeddings and FAISS | CPU memory measurements and deterministic fallback checks |
| P1 | Real-world fault-localization evaluation | Reproducible dataset and ranking protocol |
| P2 | Performance and accessibility | Profiling data and representative navigation tasks |

The [original issue drafts](docs/issues.md) record initial acceptance criteria. Milestones do not authorize execution, publication or changes to any developer checkout.
