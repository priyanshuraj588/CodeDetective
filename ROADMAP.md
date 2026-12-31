# Roadmap

The [0.1.0 pre-release](CHANGELOG.md) establishes static investigation, optional local inference and replay. The milestones below are proposed work. The [issue drafts](docs/issues.md) define acceptance criteria.

| Priority | Milestone | Dependencies |
| --- | --- | --- |
| P0 | Harden ingestion, privacy and resource boundaries | Can start immediately |
| P0 | Verify Docker and design a restricted, approval-gated runner | Isolation review and negative tests before any repository execution |
| P1 | Proof Before Patch and automated Git bisection | Verified runner and reproducible regression cases |
| P1 | Counterfactual debugging | Comparable baseline and patch runs |
| P1 | Verify local embeddings and FAISS retrieval | CPU memory measurements and deterministic fallback checks |
| P1 | Evaluate real-world fault localization | Reproducible dataset, baselines and a documented ranking protocol |
| P2 | Optimize indexing and improve frontend accessibility | Profiling data and representative navigation tasks |

Priorities express sequencing, not delivery dates. No milestone authorizes executing a repository or changing a developer's checkout.
