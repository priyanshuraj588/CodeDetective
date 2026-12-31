# CodeDetective

**Investigate. Trace. Verify.**

CodeDetective is a local-first investigation tool for Python repositories. Start with a symptom, find the definitions and callers involved, and inspect the source behind each lead. This **v0.2.0 restricted pre-release** adds hardened ingestion and an optional restricted demo to the published v0.1.0 investigation engine. Local analysis works offline. Optional local inference adds a hypothesis and can propose a diff for review.

## Why use it?

A traceback often identifies where a failure surfaced. The faulty calculation may live several calls away. CodeDetective puts source excerpts, dependency paths, related changes and candidate regression tests in one investigation record. A verified citation means the excerpt matches the indexed source. Redacted excerpts have a separate label and a hash of the displayed text. The cause still needs testing.

## Upgrading from v0.1.0

[Back up your data and re-index every repository](docs/releases/v0.2.0.md#upgrade-from-v010). Source filtering now distinguishes ordinary Python assignments from credential literals before indexing. Check filtering diagnostics in Overview. Re-indexing does not securely erase previously stored sensitive data. Review historical reports, caches, backups and exports separately.

## Quick start on Debian or Linux

Use a checkout of the project and run these commands from its root. The tested environment is Debian 13, Python 3.13 and SQLite with FTS5. Git must be available at `/usr/bin/git`. On Debian 13, install any missing prerequisites first.

```bash
sudo apt install git python3 python3-venv ca-certificates curl
```

```bash
./scripts/setup.sh
./scripts/run.sh
```

Open [localhost on port 8000](http://127.0.0.1:8000). Setup installs the pinned Python dependencies in `.venv` and applies database migrations. Initial installation needs network access. The browser libraries are included. Core analysis requires no Docker, Node.js, API keys or model downloads.

Keep the service on loopback. Ordinary analysis endpoints have no user authentication. The demo requires a separate, one-time approval. Review [security and data handling](SECURITY.md) before indexing sensitive code.

## Investigate the included example

1. Click **Index folder** beside `examples/buggy-demo-repository`. This reads source files without running the example.
2. Open **Investigate** and enter “discount_total gives 190 instead of 180 for a 10 percent discount on 200”.
3. Compare the calculation in `pricing.py` with the assertion in `test_checkout.py`. Subtracting 10 directly gives 190. A 10% discount on 200 subtracts 20.
4. In **Blast radius**, trace `pricing.discount_total` through checkout to the order endpoint and the regression test.
5. Open **Replay** to inspect the saved findings or export JSON. Review the export for private data before sharing it.

For another project, copy `.env.example` to `.env` if you do not already have one. Set `CD_APPROVED` to a JSON array of exact project folders, restart and use **Import repository**. Local Git analysis reads committed HEAD. Re-index after committing changes. Plain folders use content snapshots.

## Optional local AI

With Ollama installed and its local service running, pull one model and check the installed tag.

```bash
ollama pull qwen2.5-coder:1.5b
ollama list
```

The default model is `qwen2.5-coder:1.5b`. Set `CD_MODEL` in `.env` to select another installed local model. Restart CodeDetective after configuration changes. Refresh the page and select **Use local AI** for an investigation. The client uses `127.0.0.1:11434`. For project-local installation and CPU settings see [setup](docs/setup.md).

## Restricted demo in v0.2.0

**Disabled by default.** The Sandbox view reports rootless Docker availability, the approved image and resource limits. An explicit checkbox and a short-lived code from the local terminal authorize exactly one pricing check. The runner accepts only the bundled, hash-verified pricing function. It cannot run an imported project, model command or proposed patch.

The demo should report a failed assertion with actual 190 and expected 180. Inspect the output, exit code, elapsed time and cleanup status in execution history. Docker shares the kernel. Keep the feature disabled unless you intend to use it on a trusted machine.

Read the [setup instructions](docs/setup.md#restricted-pricing-demo), [threat model](docs/sandbox-security.md) and [local review](docs/reviews/v0.2.0.md) before enabling execution.

## Investigation features

| Capability | What you can inspect |
| --- | --- |
| Indexing | Approved folders, public GitHub imports, revision hashes, changed files and Ruff diagnostics |
| Code DNA | Python definitions, calls, imports, inheritance and static route declarations |
| Impact analysis | Reverse dependency paths, affected endpoints and test suggestions |
| Git history | Recent commits, file diffs, changed definitions and HEAD blame |
| Retrieval | SQLite keyword matches and graph neighbors combined with reciprocal rank fusion |
| Investigations | Ranked leads, verified source excerpts, optional local model proposals and an evidence graph |
| Replay and contribution planning | Saved reports, JSON export and reading plans from issue descriptions or public GitHub issue links |

## Architecture

```mermaid
flowchart TD
    UI[Browser workspace] <-->|REST and progress events| API[FastAPI]
    API --> Jobs[In-process job worker]
    Jobs --> Index[Git and folder indexing]
    Index --> Analysis[Python AST, Ruff and NetworkX]
    Analysis --> Store[(SQLite and FTS5)]
    Jobs --> Flow[LangGraph investigation]
    Flow --> Search[Keyword and graph retrieval]
    Search --> Store
    Flow -. optional .-> Model[Local Ollama]
    UI --> Approval[Explicit demo approval]
    Approval --> API
    Jobs --> Policy[Fixed demo policy]
    Policy --> Docker[Rootless Docker]
    Flow --> Verify[Source and proposal checks]
    Verify --> Reports[Replay and JSON reports]
    Reports --> Store
```

The modular monolith uses Python, FastAPI, Pydantic, SQLAlchemy and Alembic. The browser uses HTML, CSS, vanilla JavaScript, Bootstrap, Cytoscape.js, Chart.js, Highlight.js and Lucide. See [architecture](docs/architecture.md), [API](docs/api.md), [ranking methodology](docs/methodology.md) and [third-party notices](THIRD_PARTY_NOTICES.md).

## Verification

Run from the project root after setup.

```bash
source .venv/bin/activate
python -m ruff check .
python -m ruff format --check .
python -m pytest backend/tests
./scripts/test.sh
```

The approved v0.2.0 development revision passed **86 backend tests** with **90.67% local statement coverage** of `backend/app`. [Branch and PR CI](docs/releases/v0.2.0.md#verification) passed all 86 tests with 90.93% and 90.80% coverage respectively. Ruff lint and formatting passed. Bandit reported no medium or high findings. Ordinary tests mock Docker and never execute demo or imported source. One separately authorized browser run verified the pricing assertion and container cleanup.

## Limits and roadmap

Dynamic Python calls can hide dependencies. The current history window covers up to 30 commits. A missing graph path does not establish safety. Model proposals can be wrong even when citations match. Public GitHub import and issue retrieval have not been verified end to end.

Only the pricing demo can run. Broader sandbox validation, Proof Before Patch, counterfactual debugging and automated Git bisection remain planned. Live embedding and FAISS verification are pending. See the [roadmap](ROADMAP.md) and [contributing guide](CONTRIBUTING.md).

CodeDetective is available under the [MIT License](LICENSE). Vendored dependencies retain their own licenses.
