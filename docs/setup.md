# Installation and operations

## Debian 13 and compatible Linux environments

Use Python 3.13 with venv and SQLite FTS5. CodeDetective expects Git at `/usr/bin/git` and Bash for the helper scripts. Install any missing prerequisites on Debian with `sudo apt install git python3 python3-venv ca-certificates curl`. Other distributions may use different package names.

From the repository root run the following.

```bash
./scripts/setup.sh
./scripts/doctor.sh
./scripts/run.sh
```

Setup creates `.venv`, installs the 70 core and development pins, checks dependency consistency and applies Alembic migrations. CPython 3.13 on Debian x86-64 uses `scripts/manifests/core.lock` with binary-only hash checking. Other core environments use version pins. Use a fresh environment to verify artifact hashes. Doctor checks Python, Git, SQLite FTS5, packages, migration state and optional services. Missing Ollama and Docker do not prevent deterministic analysis. The run script binds to [127.0.0.1 on port 8000](http://127.0.0.1:8000). Stop with Ctrl+C.

Use `source .venv/bin/activate` for interactive commands. VS Code defaults to .venv/bin/python. Select that interpreter manually if the editor has a previous selection. Run `./scripts/test.sh` for backend verification. The browser libraries are [vendored](../THIRD_PARTY_NOTICES.md).


## Configuration

Copy .env.example to .env only if .env does not already exist. Restart the server after changes.

| Variable | Default | Purpose |
| --- | --- | --- |
| CD_APPROVED | ["examples/buggy-demo-repository"] | JSON array of exact approved directories |
| CD_DATA | data | Private SQLite database, clones and cache storage |
| CD_MAX_FILES | 3000 | File count limit for eligible inputs |
| CD_MAX_FILE | 300000 | Per-file byte threshold |
| CD_MAX_BYTES | 16000000 | Combined eligible input byte limit |
| CD_MAX_CLONE_BYTES | 128000000 | Sampled temporary clone byte threshold |
| CD_CLONE_BUDGET | 512000000 | Soft aggregate bytes for managed clones plus incoming packs |
| CD_DISK_RESERVE | 256000000 | Free byte check before indexing and during cloning |
| CD_SANDBOX_ENABLED | false | Permit approval for the fixed pricing demo |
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

The tested adapter uses CPU PyTorch, Sentence Transformers, NumPy and FAISS. CD_EMBEDDINGS selects a trusted local directory. See the [CPU setup](#cpu-semantic-preview).

CD_COVERAGE accepts a JSON mapping from exact repository source to a trusted Coverage.py JSON file exported with --show-contexts. Include a top-level commit_hash matching HEAD, repository-relative paths and pytest node IDs as contexts. Re-index to consume it. CodeDetective does not invoke repository tests to produce coverage.

## Restricted pricing demo

Static analysis works without Docker. The demo requires Linux amd64 and an active user session. Do not run scripts/install-system.sh for this path. That older helper installs a system daemon and runs a different container.

### Rootless Docker prerequisites

Follow [Docker's rootless instructions](https://docs.docker.com/engine/security/rootless/) and [cgroup guidance](https://docs.docker.com/engine/security/rootless/tips/). Confirm subordinate UID and GID allocations of at least 65,536 each, cgroup v2 and CPU, memory and PID controller delegation. Never grant Docker group access for the demo. The following Debian 13 commands require system administrator approval. Install only missing packages and load nf_tables only if needed.

```bash
sudo apt-get install --no-install-recommends uidmap iptables slirp4netns
sudo modprobe nf_tables
```

If rootless Docker is absent, download the official rootless installer as the ordinary user. Inspect its contents and compare it against the referenced docker/docker-install revision before running it. It installs binaries under ~/bin, configures a Docker context and enables the user service.

```bash
mkdir -p data
curl -fsSL https://get.docker.com/rootless -o data/rootless-install.sh
less data/rootless-install.sh
# Only after review and approval
sh data/rootless-install.sh
export PATH="$HOME/bin:$PATH"
export DOCKER_HOST="unix://$XDG_RUNTIME_DIR/docker.sock"
docker version
docker info
```

Compose is optional. To reproduce the tested user-scoped plugin installation, first ensure there is no existing plugin to overwrite. Use the checksummed Linux amd64 build.

```bash
curl -fLsS https://github.com/docker/compose/releases/download/v5.8.1/docker-compose-linux-x86_64 -o data/compose
echo 'cf2713394ca63900da5d00e0be12045634cea93a504e1ab2f2ae24eed7f2d359  data/compose' | sha256sum -c - &&
  install -D -m 0755 data/compose "$HOME/.docker/cli-plugins/docker-compose"
docker compose version
```

### Opt in and approve one run

Use the rootless context to pull the reviewed image once. The application never downloads images automatically.

```bash
docker pull docker.io/library/python@sha256:493c6c74ffc9a9c235ac232846b1fef2820e08dcdf3ac3218b31a9ca074ff66d
```

Set `CD_SANDBOX_ENABLED=true` in the local .env and restart scripts/run.sh. The app looks for Docker in ~/bin/docker or /usr/bin/docker and uses only the current user's /run/user/UID/docker.sock. A remote or system daemon will not work. Check the Sandbox page for readiness.

When you intend to authorize one run, open another terminal in the project root.

```bash
.venv/bin/python -m backend.app.sandbox.approval
```

Enter the one-time code only in the local Sandbox form, read the warning and confirm the checkbox. Run the check. The expected result is a failed regression with actual 190 and expected 180. Verify that cleanup is confirmed. No imported project is selected for execution. Turn off CD_SANDBOX_ENABLED and restart to disable execution. See the [security design](sandbox-security.md) for limitations.

## Dependency checks

Use a separate virtual environment for pip-audit. These commands send public dependency names and versions to the advisory service. Audit the runtime and development lists separately to cover every explicit pin.

```bash
python3 -m venv data/audit/venv
data/audit/venv/bin/pip install pip-audit
data/audit/venv/bin/pip-audit -r requirements.txt --no-deps --disable-pip
data/audit/venv/bin/pip-audit -r requirements-dev.txt --no-deps --disable-pip
```

This checks known advisories. It does not verify artifact hashes or cover the image, frontend libraries or OS packages.

## Upgrade and troubleshooting

Stop the previous instance before upgrading its database. Back up the complete private data directory while stopped. Run `./scripts/run.sh` to migrate through aa17 (indexes) and aa18 (vectors). Check `.venv/bin/alembic current` for aa18. For each older repository select **Overview → Re-index** and check the filtering diagnostics, a known symbol and a caller. **Repositories → Delete** requires confirmation and also removes its saved investigations and managed clone. Deletion and re-indexing do not securely erase historical database pages, backups, caches or exports. The previous file-based vector cache is ignored and retained. Use a separate empty CD_DATA directory for a clean trial. The application now refuses a second worker for the same storage. A lock error means another process may still be active. Stop it normally or choose separate storage. Do not remove lock files.

If port 8000 is busy, use `CD_PORT=8010 CD_DATA=data/trial ./scripts/run.sh` from the shell and open http://127.0.0.1:8010. If indexing fails, check available space, folder approval, parser complexity and size limits. Large directories can exceed the cooperative 180-second deadline. If inference fails, inspect report diagnostics and check the exact model tag with Ollama. Plain folders have no commit timeline. The pricing walkthrough offers a separately labeled synthetic Git history.

For a separately approved two-run check select **Compare baseline and pinned correction** in Sandbox. Issue the matching code with `.venv/bin/python -m backend.app.sandbox.approval --compare`. Review both cleanup states. A successful run tests only the bundled pricing input. A live rootless run confirmed the two expected outcomes and both removals.

## CPU semantic preview

The optional setup requires a network connection, disk for a separate environment and a CPU-compatible x86-64 Linux installation. Review the scripts before running. The optional installer also enforces `scripts/manifests/semantic.lock` with 27 pins including the CPU torch wheel. All 97 local artifact hashes were checked. Core setup and a semantic installation dry run used cached wheels. The updated semantic installer has not been tested against an empty download cache.

```bash
./scripts/setup-semantic.sh
./scripts/preview.sh
```

The preview runs on [port 8010](http://127.0.0.1:8010) using data/completion-demo. It selects .venv-semantic after verifying the model manifest and detecting optional packages. The MiniLM revision is 1110a243fdf4706b3f48f1d95db1a4f5529b4d41. The setup downloads only model configuration, tokenizer files and safetensors. Keep data/minilm dedicated to that copy. No optional software is installed at launch. Check Settings and search hit channels. A missing snapshot, a busy encoder or more than 3,000 symbols may leave only lexical, graph and history results. If the checksum fails, preserve the suspect directory separately and install into an empty destination.

For live CPU checks run `HF_HUB_OFFLINE=1 .venv-semantic/bin/pytest backend/tests/check_semantic.py`. Source policy 3 requires re-indexing older repositories even on an up-to-date database. To repair a digest mismatch use **Import repository** with the same source. The current snapshot is rebuilt from the approved path.

## Isolated sandbox preview

For an explicitly authorized session launch `CD_SANDBOX_ENABLED=true ./scripts/preview.sh`. Never start a second worker against this storage. For each operation select it in Sandbox and run the displayed terminal command. Preview approvals need the same data directory and opt-in environment. For example, to authorize only bisection use the following command.

```bash
CD_DATA=data/completion-demo CD_SANDBOX_ENABLED=true .venv/bin/python -m backend.app.sandbox.approval --bisect
```

Use no flag for a baseline, `--compare` for the correction or `--counterfactual` for the fractional input. The code expires after 120 seconds. Enter it only in the local form and check the operation description before consenting. A new code replaces any older one. If cleanup fails, inspect the rootless daemon and the journal as described in [sandbox security](sandbox-security.md). Restart without opt-in to disable execution.

## Reopen the isolated local demonstration

After the optional CPU setup, use this environment to open the walkthrough on port 8000. Stop an existing server on that port first. The directory is created if missing. Keep it private. For the core-only path omit CD_RUNTIME and CD_EMBEDDINGS.

```bash
CD_DATA=data/final-demo CD_SANDBOX_ENABLED=false CD_RUNTIME=.venv-semantic \
CD_EMBEDDINGS=data/minilm HF_HUB_OFFLINE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 \
./scripts/run.sh
```

Start `./scripts/ollama.sh serve` separately if the project-local binary and model are installed. Refresh the dashboard after service changes.
