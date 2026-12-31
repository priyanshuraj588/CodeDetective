# CodeDetective

**Investigate. Trace. Verify.**

CodeDetective is a local-first investigation tool for Python repositories. Start with a symptom, find the definitions and callers involved, and inspect the source behind each lead. This **development pre-release** targets v1.0.0. The published baseline is v0.2.0. Local analysis works offline. Optional local inference adds a hypothesis and can propose a diff for review.

![Local pricing investigation dashboard](docs/screenshots/overview.png)

[Source explorer](docs/screenshots/explorer.png) · [Dependency graph](docs/screenshots/graph.png) · [Impact](docs/screenshots/impact.png) · [Git comparison](docs/screenshots/history.png) · [Replay](docs/screenshots/replay.png)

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

Keep the service on loopback. Ordinary analysis endpoints have no user authentication. The demo requires a separate, one-time approval. Review [security and data handling](SECURITY.md) before indexing sensitive code.

## Investigate the included example

1. On an empty dashboard, click **Index folder** beside `examples/buggy-demo-repository`. This reads source files without running the example.
2. Open **Investigate** and enter “Why does discount_total(200, 10) return 190 instead of 180?”.
3. Compare the calculation in `pricing.py` with the assertion in `test_checkout.py`. Subtracting 10 directly gives 190. A 10% discount on 200 subtracts 20.
4. In **Blast radius**, trace `pricing.discount_total` through checkout to the order endpoint and the regression test.
5. Compare the predicted outcomes in **Counterfactuals** and inspect the pinned diff in **Proof Before Patch**. The demo folder is a snapshot without Git commits. Git history needs an approved Git project.
6. Open **Replay** to compare saved leads or download JSON and Markdown. Review the export for private data before sharing it.

![Evidence and alternative hypotheses](docs/screenshots/review.png)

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

## Restricted pricing demo

**Disabled by default.** The Sandbox view reports rootless Docker availability, the approved image and resource limits. An explicit checkbox and a short-lived code from the local terminal authorize either one baseline check or a comparison with one fixed, hash-pinned correction. The comparison uses a second disposable container only after a reproduced failure and confirmed cleanup. Imported projects and model output cannot run.

The demo should report a failed assertion with actual 190 and expected 180. Inspect the output, exit code, elapsed time and cleanup status in execution history. Docker shares the kernel. Keep the feature disabled unless you intend to use it on a trusted machine.

Read the [setup instructions](docs/setup.md#restricted-pricing-demo), [threat model](docs/sandbox-security.md) and [local review](docs/reviews/v0.2.0.md) before enabling execution.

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

The local branch passed **93 backend tests at 91.18% statement coverage** plus two optional Chrome tests. Ruff, Bandit at medium severity and above, pip check and both pinned dependency audits passed. One live Qwen investigation completed in 15.8 seconds. Docker comparison and encoder integration used test doubles. See the [verification record and outstanding issues](docs/reviews/completion.md).

On this CPU, 100 generated files indexed in 7.50 s. Median search was 2.18 ms with loaded context. Recall@5 and MRR@5 were both 1.00 on 100 exact-name queries. These are synthetic lookup results. [Benchmark conditions and reproduction](docs/benchmarks.md).

## Limits and roadmap

Static graphs can miss dynamic dispatch. The history window covers up to 30 commits. Model claims remain hypotheses. GitHub import and issue retrieval lack end-to-end verification in this review. The demo comparison needs live validation. General patch execution, experimental counterfactual runs, automated bisection and live embedding and FAISS validation remain open. See the [roadmap](ROADMAP.md) and [contributing guide](CONTRIBUTING.md).

CodeDetective is available under the [MIT License](LICENSE). Vendored dependencies retain their own licenses.
