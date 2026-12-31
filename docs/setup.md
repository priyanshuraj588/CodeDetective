# Installation and operations

## Debian 13 and compatible Linux environments

Use Python 3.13 with venv and SQLite FTS5. CodeDetective expects Git at `/usr/bin/git` and Bash for the helper scripts. Install any missing prerequisites on Debian with `sudo apt install git python3 python3-venv ca-certificates curl`. Other distributions may use different package names.

From the repository root run the following.

```bash
./scripts/setup.sh
./scripts/doctor.sh
./scripts/run.sh
```

Setup creates `.venv`, updates pip, setuptools and wheel, installs requirements-dev.txt (including requirements.txt), checks dependency consistency and applies Alembic migrations. Doctor checks Python, Git, SQLite FTS5, packages, migration state and optional services. Missing Ollama and Docker do not prevent deterministic analysis. The run script binds to [127.0.0.1 on port 8000](http://127.0.0.1:8000). Stop with Ctrl+C.

Use `source .venv/bin/activate` for interactive commands. VS Code defaults to .venv/bin/python. Select that interpreter manually if the editor has a previous selection. Run `./scripts/test.sh` for backend verification. The browser libraries are [vendored](../THIRD_PARTY_NOTICES.md).

No Docker installation is needed for this release. The separate scripts/install-system.sh helper changes Debian packages and apt sources, installs a privileged Docker daemon and runs hello-world. Review it before any use. It does not enable a sandbox or change group membership.

## Configuration

Copy .env.example to .env only if .env does not already exist. Restart the server after changes.

| Variable | Default | Purpose |
| --- | --- | --- |
| CD_APPROVED | ["examples/buggy-demo-repository"] | JSON array of exact approved directories |
| CD_DATA | data | Private SQLite database, clones and cache storage |
| CD_MAX_FILES | 3000 | File count limit for eligible inputs |
| CD_MAX_FILE | 300000 | Per-file byte threshold |
| CD_MAX_BYTES | 16000000 | Combined eligible input byte limit |
| CD_MODEL | qwen2.5-coder:1.5b | Installed local Ollama tag |

Select a trusted project root, never an entire home directory. Keep private paths in the ignored .env file. Re-index after new commits. See [security](../SECURITY.md) for clone and storage limits.

## Optional Ollama on Linux

If Ollama is already running locally, check `ollama list` and pull only the desired missing model. For a project-local installation on Linux amd64, use the [official archive](https://docs.ollama.com/linux) with curl, tar and zstd. Skip the archive steps if data/ollama/bin/ollama already exists.

```bash
mkdir -p data/ollama
curl -fL https://ollama.com/download/ollama-linux-amd64.tar.zst -o data/ollama.tar.zst
tar --zstd -xf data/ollama.tar.zst -C data/ollama
./scripts/ollama.sh serve
```

In a second terminal run `./scripts/ollama.sh list`. If necessary, run `./scripts/ollama.sh pull qwen2.5-coder:1.5b`. The wrapper selects local storage, disables cloud features, requests CPU operation and binds to loopback. Use one Ollama server at a time. Refresh the browser after starting it. If the requested model is missing, analysis falls back to deterministic findings.

## Experimental retrieval and optional coverage

The embedding adapter needs Sentence Transformers, CPU PyTorch and NumPy, optionally faiss-cpu. These are outside the tested dependency set. CD_EMBEDDINGS points to a trusted local all-MiniLM-L6-v2 directory. Use a distinct directory after replacing weights so cached vectors stay separate. Live model and vector index validation are pending.

CD_COVERAGE accepts a JSON mapping from exact repository source to a trusted Coverage.py JSON file exported with --show-contexts. Include a top-level commit_hash matching HEAD, repository-relative paths and pytest node IDs as contexts. Re-index to consume it. CodeDetective does not invoke repository tests to produce coverage.
