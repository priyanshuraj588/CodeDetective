# Security design for the restricted pricing demo

## Scope and threat model

This branch accepts `pricing-regression`, `pricing-comparison`, `pricing-counterfactual` and `pricing-bisect`. Each code is bound to its operation. The bundled Python function is first-party code pinned by SHA-256. The HTTP interface has no fields for source, directory, image, arguments or shell text. Opening the screen, indexing a project, asking the model a question or installing Docker cannot start the demo.

Treat imported repositories, Git history, logs, issue text, model output, browser requests and container output as untrusted. Protect the original checkout, host credentials, private services and local machine resources. Threats include coercing a local service through another website, injecting a different command, swapping the demo, exposing host files and leaving a runaway process.

Trust the local developer account, application code, installed binaries, private data directory, host kernel, rootless Docker installation and the reviewed image contents. The application is designed for one user, one worker and loopback only. It cannot protect against a process that already controls the same user account. Such a process could access the Docker socket directly or replace application files.

## Authorization and execution

1. The developer opts in with CD_SANDBOX_ENABLED and restarts the process. Default is false. A status probe checks the fixed per-user Unix socket, rootless mode, built-in seccomp, cgroup v2 with systemd, required limit support, image digest and file integrity. Status probes never start a container.
2. The developer runs the [local approval command](setup.md#restricted-pricing-demo) from a terminal. It generates 192 random bits, displays a code and replaces the previous operation-specific digest in a private directory. The browser cannot fetch the code. It expires after 120 seconds.
3. The user checks the explicit consent box and submits the code. The API requires a loopback Host, a matching Origin, the custom write header and strict JSON. It rejects additional fields. The server consumes the code before queueing and refuses a busy worker. A rejected busy submission needs a new code. Neither the code nor its digest is included in the job record.
4. The worker rechecks availability and reads only examples/buggy-demo-repository/pricing.py. The source hash must match the constant in [policy.py](../backend/app/sandbox/policy.py). It passes those verified bytes, a preamble and the fixed check on stdin. No checkout, bind mount, Docker socket or host environment is passed through. The application never executes the source on the host.
5. The container preamble checks its effective identity, kernel flags, network interfaces, read-only root, workspace and cgroup limits. If a check fails the demo does not run. The regression compares `discount_total(200, 10)` with 180. The known bug returns 190. A completed assertion failure is distinct from an infrastructure error.
6. Job updates use the existing SQLite and SSE path. The UI displays escaped output and the latest 25 jobs. Cancellation is cooperative during probes and checked while subprocesses run. The Docker client process group is stopped on timeout, cancellation or output overflow. The worker attempts forced removal in a finally block, including failed creation. If removal fails it checks for the named container. An unconfirmed cleanup is visible with its unique name.

## Fixed policy

| Control | Value |
| --- | --- |
| Image | Official Python 3.13 slim Trixie, Linux amd64 manifest pinned in policy.py. No implicit pulls |
| Identity | UID and GID 65532 under a rootless daemon |
| Privileges | All capabilities dropped, no-new-privileges, built-in seccomp, no privileged mode |
| Network and namespaces | Network none, private PID by Docker default, IPC none, private cgroup namespace |
| Files | Read-only root, disposable 8 MiB noexec/nosuid/nodev tmpfs at /work, no host mounts |
| CPU, memory and processes | 0.5 CPU, 128 MiB memory, equal memory-plus-swap limit, 32 PIDs, 64 file descriptors, no core dumps |
| Time | 12-second in-container alarm, 15-second attached client deadline, separate 4-second CLI deadlines for probes, create and cleanup |
| Output | 16 KiB combined stdout/stderr limit, no Docker log driver storage. Overflow discards the partial buffer and records truncation |
| Input | Isolated Python with bytecode writes disabled, cleared environment except fixed PATH, HOME and TMPDIR |

## Verification and residual risk

A prior v0.2.0 authorized browser run on Debian 13 with rootless Docker 29.10.2 passed the runtime policy checks, reported the expected failed assertion (exit 1) and confirmed removal. A separate Docker listing found no labeled container. The execution time recorded was 771 ms. This test observed the configured limits through cgroup files and network interfaces. It did not exhaust resources or attempt external traffic.

Mocked tests cover missing Docker, missing image, insufficient isolation, tampered inputs, denial, one-time use, cancellation, timeout, overflow and cleanup errors. These are not live stress or kernel-escape tests. The worker deadlines are separate, so 15 seconds is not an end-to-end request deadline. Forced server termination or daemon loss can leave an orphan. Inspect the rootless context with `docker ps -a --filter label=io.codedetective.demo=pricing-v1` if cleanup is uncertain. Review ownership before manual removal.

Docker shares the kernel. Rootless mode reduces host privilege but cannot eliminate kernel or runtime vulnerabilities. A pinned digest fixes identity and requires deliberate updates as vulnerabilities are discovered. Review the Dockerfile and image provenance before updating the digest. Do not extend this runner to arbitrary repositories. Future work includes recovery without an intact journal, stronger isolation evaluation, hard transfer quotas and live failure-path testing under separate approval.

## Comparison and interrupted runs

The comparison code permits at most two fresh containers with the same regression. Only a verified policy marker, baseline assertion failure and confirmed removal permit the second run. The application derives the correction from the pinned bytes using one fixed substitution and checks a second SHA-256. The API never consumes a diff. The baseline outcome remains separate from the nested after result. Inspect each result for cancellation, timeout or unconfirmed cleanup. Comparison results live in sandbox history independently of investigation reports.

Separate Linux file locks serialize one-time token consumption and execution per private data directory. The runner records a unique name in .active-demo and flushes the journal before creation. Only a validated 64-character ID returned by Docker is used to attach and clean up a successful creation. A failed or interrupted create triggers journal and label verification before removal. This updated path was tested with mocks only. When enabled, startup and the next approved run retry cleanup of that name with the pricing label, removing by container ID. Uncertain recovery blocks that run. Missing journals, power loss, concurrent daemon changes and containers created by earlier versions still require manual review. Earlier live comparison and reconciliation of a created, unstarted container passed. Daemon interruption remains untested.

## Live fixture verification

A previous user authorization covered the following bounded checks before the final container identity changes. The browser submitted operation-specific one-time approvals to rootless Docker 29.10.2. The comparison observed 190 then 180. The counterfactual observed 190 then 199.9 after changing the input from 10 to 0.1. Four bisection probes observed pass, fail, pass, fail and selected fixture commit 96a50ddd19ab8fc82066b272c227d084b4ed088c. All eight checks confirmed cleanup. Bisection assumes a single monotonic transition. It does not locate a regression in the selected imported repository.

A separate baseline check with the client deadline shortened to 50 ms timed out and confirmed removal. A created, unstarted container was inspected and reconciled twice. The first reconciliation removed it, the second found no outstanding work. A final label query returned no containers. Inspection showed network none, no mounts, read-only root, unprivileged mode, 0.5 CPU, 128 MiB and 32 PIDs. The live harness also checked kernel-observed cgroups, identity, seccomp, capabilities and interfaces. No resource exhaustion, escape attempts or daemon disruption were performed. Mock tests cover additional failure paths.

[Comparison](screenshots/compare.png) · [Counterfactual](screenshots/counterfactual.png) · [Bisection](screenshots/bisect.png)
