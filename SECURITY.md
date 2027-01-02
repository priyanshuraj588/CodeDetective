# Security and privacy

CodeDetective is a single-user, loopback-only developer tool. Start it with scripts/run.sh. Never expose it through a public listener, shared reverse proxy or port forwarding. Local processes can read the ordinary API and submit analysis requests. Host and Origin checks are browser protections. They do not authenticate a local OS user.

## Ingestion and data handling

- Approve only trusted project roots and Git metadata. Use private directories that other users cannot change. Local Git analysis reads committed blobs. Folder scanning rejects symlink paths, skips hard links and rechecks opened files using directory-relative descriptors.
- Remote imports accept public GitHub HTTPS repository addresses. Git runs with fixed operations, no shell, disabled redirects, hooks and credential prompts, and a reduced environment. GitHub issue requests use a fixed API host. Ollama requests use loopback. These HTTP clients disable proxy inheritance and redirects and limit JSON responses.
- File, symbol, subprocess and queue limits reduce resource use. Clone monitoring samples temporary disk usage. It can overshoot and does not cap every transferred byte. Git metadata, decompression, ignore rules and Python parsing still consume host resources. Do not treat ingestion as isolated from hostile input.
- Common key, bearer, credential and password patterns are filtered from inputs and redacted from reports. This is heuristic. Remove sensitive data yourself before indexing, requesting inference or sharing reports. Older snapshots, commits and exports can still contain secrets. Redaction does not retroactively erase stored data or provide secure deletion.
- The ignored data directory contains plaintext code, reports, clones, model assets and job history. Keep custom CD_DATA locations private and outside version control. Index deletion does not remove every cache or exported copy.

## Upgrading indexes

Follow the [backup and re-index procedure](docs/releases/v0.2.0.md#upgrade-from-v010) for every existing repository. Python AST checks and pattern matching filter source before indexing. Replay and export withhold original hashes for redacted excerpts and show a digest of the displayed text. Historical verification can be incomplete. Treat all previous storage and exported copies as potentially sensitive.

## Execution boundary

The v0.2.0 restricted pre-release adds an optional, disabled-by-default [restricted demo](docs/sandbox-security.md). The fixed pricing operations can run only two pinned first-party implementations. Approval covers a baseline, a correction comparison, a fractional input comparison or at most four probes of a synthetic Git history. Each requires its own code. Imported projects and AI-generated patches remain ineligible. A source citation or a valid diff cannot prove a fix.

The Docker group can give root-equivalent access to the host. Do not add the application account to it. The demo requires [rootless Docker](https://docs.docker.com/engine/security/rootless/) with a local user socket, cgroup v2 and seccomp. Protect that socket as carefully as your user account. The container shares the host kernel and is unsuitable for running arbitrary untrusted code.

Use a single worker. Approval consumption and execution use separate nonblocking Linux file locks in the private data directory. Enabled startup retries cleanup of a journalled container after name and label checks. A crash or daemon outage can interrupt cleanup. Follow the [recovery guidance](docs/sandbox-security.md) and inspect cleanup status before another run.

## Reporting

Report issues privately to the maintainer. Use GitHub private vulnerability reporting if available. Otherwise request a private contact channel without disclosing exploit details publicly. Include the affected revision, observed impact and a minimal synthetic reproduction. Never submit private repositories, tokens, one-time codes or unredacted logs.

## Server ownership

One server holds an exclusive advisory lock per private data directory from startup reconciliation through job cancellation and cleanup at shutdown. Use local storage with Linux file locking. Avoid simultaneous upgrades. A rootless Docker create must return a full container ID before attachment. Uncertain create outcomes use the separate journal and label check. Crash recovery can still require manual inspection.

## Current data policy

Source policy 3 masks literal values inside credential dictionaries. Older indexes require re-indexing. Reads check file digests and re-indexing can repair inconsistent bodies. Digests cannot authenticate a database against someone able to replace both data and digest. The application trusts the developer account and local model directory. Keep both private. The optional installer checks the model manifest, selects safetensors and keeps model loading offline. Setup enforces SHA-256 wheel locks on Linux x86-64 CPython 3.13. Other core platforms use version pins. A matching digest cannot establish the safety of a dependency or verify an already installed environment. Dependency audits cover public Python advisories only.
