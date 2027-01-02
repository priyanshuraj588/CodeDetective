# CodeDetective

**Investigate. Trace. Verify.**

CodeDetective is a local-first investigation tool for Python repositories. Start with a symptom, find the definitions and callers involved, and inspect the source behind each lead. This branch contains [**v1.0.0-rc.1**](docs/releases/completion.md) for local evaluation. The published baseline is v0.2.0. Local analysis works offline. Optional local inference adds a hypothesis and can propose a diff for review.

![Local pricing investigation dashboard](docs/screenshots/overview.png)

[Source explorer](docs/screenshots/explorer.png) · [Dependency graph](docs/screenshots/graph.png) · [Impact](docs/screenshots/impact.png) · [Git comparison](docs/screenshots/history.png) · [Replay](docs/screenshots/replay.png)

[Live semantic search](docs/screenshots/semantic.png) · [Qwen review](docs/screenshots/live-review.png) · [Mobile](docs/screenshots/mobile.png) · [Docker comparison](docs/screenshots/compare.png) · [Counterfactual](docs/screenshots/counterfactual.png) · [Bisection](docs/screenshots/bisect.png)

## Why use it?

A traceback often identifies where a failure surfaced. The faulty calculation may live several calls away. CodeDetective puts source excerpts, dependency paths, related changes and candidate regression tests in one investigation record. A verified citation means the excerpt matches the indexed source. Redacted excerpts have a separate label and a hash of the displayed text. The cause still needs testing.

## Upgrading an existing installation

[Back up your data and review migrations](docs/setup.md#upgrade-and-troubleshooting). Source filtering now distinguishes ordinary Python assignments from credential literals before indexing. Check filtering diagnostics in Overview. Re-indexing does not securely erase previously stored sensitive data. Review historical reports, caches, backups and exports separately.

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

For the isolated pricing preview, use `./scripts/preview.sh` and open [port 8010](http://127.0.0.1:8010). This keeps data in `data/completion-demo`. To add the optional CPU stack, read the [installation guide](docs/setup.md#cpu-semantic-preview) first. Source policy 3 requires a new scan for older indexes.

Keep the service on loopback. Ordinary analysis endpoints have no user authentication. The demo requires a separate, one-time approval. Review [security and data handling](SECURITY.md) before indexing sensitive code.

## Investigate the included example

1. On an empty dashboard, click **Index folder** beside `examples/buggy-demo-repository`. This reads source files without running the example.
2. Follow **Pricing walkthrough** to open the source and dependency neighborhood, then **Investigate**. Keep local AI unchecked for a deterministic run. The demo pre-fills this query.

   > Why does discount_total(200, 10) return 190 instead of 180? Identify the root cause, provide verified source evidence, analyze the blast radius and recommend a correction without modifying the original repository.

3. Compare the calculation in `pricing.py` with the assertion in `test_checkout.py`. Subtracting 10 directly gives 190. A 10% discount on 200 subtracts 20.
4. In **Blast radius**, trace `pricing.discount_total` through checkout to the order endpoint and the regression test.
5. Compare the predicted outcomes in **Counterfactuals** and inspect the pinned diff in **Proof Before Patch**. Copy the test sketch for manual review. In **Git history**, inspect the separate five-commit synthetic fixture and its suggested midpoint. This static view requires no Docker. The demo folder itself has no Git commits.
6. Open **Replay**, filter by title or #ID and compare two saved reports. Open a report to download JSON and Markdown. Review the export for private data before sharing it.

![Evidence and alternative hypotheses](docs/screenshots/live-review.png)

[Review the correction](docs/screenshots/proof.png) · [Inspect the evidence graph](docs/screenshots/evidence.png)

```mermaid
flowchart LR
    Symptom --> Retrieval --> Citations --> Leads
    Leads --> Impact --> Tests
    Leads --> Predictions --> Review
    Review --> Replay --> Export
    Review -. separate approval for pinned demo only .-> Sandbox
```

For another project, copy `.env.example` to `.env` if you do not already have one. Set `CD_APPROVED` to a JSON array of exact project folders, restart and use **Import repository**. Local Git analysis reads committed HEAD. Re-index after committing changes. Plain folders use content snapshots.

## Optional local AI

With Ollama installed and its local service running, pull one model and check the installed tag.

```bash
ollama pull qwen2.5-coder:1.5b
ollama list
```

The default model is `qwen2.5-coder:1.5b`. Set `CD_MODEL` in `.env` to select another installed local model. Restart CodeDetective after configuration changes. Refresh the page and select **Use local AI** for an investigation. The client uses `127.0.0.1:11434`. For project-local installation and CPU settings see [setup](docs/setup.md).

## Optional semantic retrieval

On x86-64 Linux, run `./scripts/setup-semantic.sh` once to download the CPU dependencies and pinned MiniLM snapshot. Start the preview with `./scripts/preview.sh` on a free port 8010. Check **Settings** and select hybrid search. Inspect the channels on each result to confirm vector matches. [Setup and fallback behavior](docs/setup.md#cpu-semantic-preview).

## Restricted pricing demo

**Disabled by default.** The Sandbox view reports rootless Docker availability, the approved image and resource limits. An explicit checkbox and a short-lived code from the local terminal authorize one selected pricing operation. Choose a baseline check, pinned correction, fractional input trial or bisection of a separate five-commit fixture. The comparison uses a second disposable container only after a reproduced failure and confirmed cleanup. Imported projects and model output cannot run.

The baseline check should report a failed assertion with actual 190 and expected 180. Inspect the output, exit code, elapsed time and cleanup status in execution history. Docker shares the kernel. Keep the feature disabled unless you intend to use it on a trusted machine.

Read the [setup instructions](docs/setup.md#restricted-pricing-demo), [threat model](docs/sandbox-security.md) and [local review](docs/reviews/completion.md) before launching with `CD_SANDBOX_ENABLED=true ./scripts/preview.sh`.

## Investigation features

| Capability | What you can inspect |
| --- | --- |
| Indexing | Approved folders, public GitHub imports, revision hashes, changed files and Ruff diagnostics |
| Code DNA | Python definitions, calls, imports, inheritance and static route declarations |
| Impact analysis | Reverse dependency paths, affected endpoints and test suggestions |
| Git history | Recent commits, file diffs, changed definitions and HEAD blame |
| Retrieval | SQLite FTS5, graph neighbors, matching commit messages and optional local vectors combined with reciprocal rank fusion |
| Investigations | Ranked leads, verified source excerpts, optional local model proposals and an evidence graph |
| Replay and contribution planning | Saved reports, comparison, JSON and Markdown export and reading plans from issue descriptions or public GitHub issue links |

## Architecture

```mermaid
flowchart TD
    UI[Browser workspace] <-->|REST and progress events| API[FastAPI]
    API --> Jobs[In-process job worker]
    Jobs --> Index[Git and folder indexing]
    Index --> Analysis[Python AST, Ruff and NetworkX]
    Analysis --> Store[(SQLite and FTS5)]
    Jobs --> Flow[LangGraph investigation]
    Flow --> Search[Keyword, graph, history and optional vectors]
    Search --> Store
    Flow -. optional .-> Model[Local Ollama]
    UI --> Approval[Explicit demo approval]
    Approval --> API
    Jobs --> Policy[Fixed demo policy]
    Policy --> Docker[Rootless Docker]
    Flow --> Verify[Source and proposal checks]
    Verify --> Reports[Replay and reports]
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

Pull requests to main run the core checks, publish a coverage summary and audit the Python pins. To run the additional checks locally with Chrome and the semantic setup installed, use

```bash
.venv/bin/pytest backend/tests/check_workspace.py backend/tests/check_evidence_ui.py
HF_HUB_OFFLINE=1 .venv-semantic/bin/pytest backend/tests/check_semantic.py
```

The final local verification run passed **129 tests at 95.22% statement coverage**. Two separate Chrome checks and two live CPU retrieval tests passed. A local Qwen investigation completed in 23.04 seconds with six citations. An earlier separately approved rootless Docker comparison reproduced 190 and observed 180 after the correction. The fractional input yielded 199.9. Four probes identified the first failing fixture revision.

On seven queries covering three upstream fixes in Requests and Flask, hybrid retrieval achieved 0.643 Recall@5, 0.643 MRR@5 and 4/7 top-one hits. Median hybrid retrieval took 316.91 ms. Both ambiguous Requests queries missed the top five. [Benchmark methods and limitations](docs/benchmarks.md) · [Acceptance checklist](docs/reviews/completion.md).

## Limits and roadmap

Python dispatch can hide dependencies. The history window covers up to 30 commits. Model claims remain hypotheses. A read-only check indexed this public repository and loaded issue #8. Other projects can encounter GitHub limits. Execution is restricted to pinned pricing examples. The host has soft clone budgets and no hard SQLite quota. Priorities include hard storage limits, broader defect benchmarks and assistive technology testing. Read the [roadmap](ROADMAP.md) and [contributing guide](CONTRIBUTING.md).

CodeDetective is available under the [MIT License](LICENSE). Vendored dependencies retain their own licenses.
