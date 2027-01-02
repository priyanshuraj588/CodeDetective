# Contributing to CodeDetective

Start with the [setup guide](docs/setup.md). Use synthetic fixtures and keep the application usable without a model or network connection. For private security reports follow [SECURITY.md](SECURITY.md).

## Branches and commits

Keep main releasable. Start each major addition on a branch from an up-to-date main.

```bash
git switch main
git pull --ff-only
git switch -c feat/impact-paths
```

Use a short imperative subject and explain the reasoning, evidence and limits in the body. Commit each coherent milestone after testing it. Review the staged diff, including new files, before committing.

| Prefix | Example |
| --- | --- |
| feat | feat: show caller paths in reports |
| fix | fix: preserve line numbers for decorated functions |
| docs | docs: explain snapshot identifiers |
| test | test: cover recursive imports |
| refactor | refactor: extract history ranking |
| perf | perf: reuse unchanged symbol chunks |
| security | security: restrict local file reads |
| chore | chore: update browser license notices |

Do not force-push or rewrite published history without explicit maintainer approval.

## Pull request checklist

- Explain the problem, approach, user-visible behavior and known tradeoffs.
- Add or update regression tests under `backend/tests`. Keep repository inputs inert.
- Run `./scripts/test.sh`, `.venv/bin/python -m ruff check .` and `.venv/bin/python -m ruff format --check .`.
- Include Alembic migrations for schema changes. Document evidence, scoring and API changes.
- Inspect `git diff --cached --check` and `git diff --cached` for accidental data, model files or credentials.
- Open a pull request targeting main. Include the checks you ran and any gaps.

Release maintainers should verify a clean checkout, review the destination and visibility, then obtain publication approval before pushing a release commit and annotated version tag.

## Local integration checks

With Chrome installed, run `.venv/bin/pytest backend/tests/check_workspace.py backend/tests/check_evidence_ui.py`. These optional tests use synthetic data and mock unavailable services. Use `.venv/bin/python -m scripts.benchmark` for the [offline benchmark](docs/benchmarks.md). Review all screenshots for personal data before staging them.

Pull requests targeting main run the backend suite with a 91.18% statement coverage floor, Ruff, Bandit and a Python dependency audit. The audit maps the CPU build of torch to the upstream version. Run the [live semantic checks](docs/setup.md#cpu-semantic-preview) separately when changing retrieval. Keep model downloads and Docker execution out of the default test suite.

## Dependency and performance checks

Keep version pins and the corresponding [platform manifests](scripts/manifests/) in sync. Review each wheel against the upstream release digest, including the CPU-only torch build. Never relax hash checking to accommodate a missing artifact. Test a fresh environment and run `.venv/bin/python -m scripts.benchmark --check` on an idle machine. Report workload, hardware and variance when comparing changes. Follow the [acceptance checklist](docs/reviews/completion.md) and distinguish mock, static and live evidence.
