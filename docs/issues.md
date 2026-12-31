# Proposed GitHub issues

Each section is a proposed issue. P0 covers prerequisites for trustworthy execution. P1 covers investigation capabilities and validation. P2 covers improvements informed by measurement and user feedback.

## Restricted Docker sandbox

**Priority P0.** Establish an isolated execution boundary before enabling any repository test runs.

- [ ] Verify Docker Engine and Compose on Debian 13 and document daemon access risks.
- [ ] Require explicit per-run approval and allowlisted commands. Disable networking, run unprivileged, drop capabilities and enforce CPU, memory, process, output and time limits.
- [ ] Use disposable copies. Exclude host credentials, the Docker socket and writable host checkouts.
- [ ] Test denial, cancellation, cleanup and resource limits with controlled synthetic fixtures. Fail closed when isolation is unavailable.

## Proof Before Patch

**Priority P1.** Depends on the verified runner. Compare a regression case before and after a proposed change.

- [ ] Record the revision, selected test, command, baseline outcome and bounded output.
- [ ] Apply only a reviewed diff inside an isolated copy. Repeat the same test in the same environment.
- [ ] Show the unified diff and classify reproduced failure, passing regression, persistent failure and inconclusive results separately.
- [ ] Verify cancellation and failure leave the original checkout unchanged.

## Counterfactual Debugging

**Priority P1.** Depends on comparable baseline and patch runs.

- [ ] Capture the suspected cause and a minimal temporary intervention for review.
- [ ] Run approved baseline, intervention and proposed fix in separate disposable copies under identical conditions.
- [ ] Include outcomes and diffs in replay. Mark flaky, confounded or unreproduced cases inconclusive.
- [ ] Cover both a supported and a contradicted hypothesis in synthetic tests.

## Automated Git bisection

**Priority P1.** Depends on the verified runner and a reproducible regression.

- [ ] Require known good and bad revisions, a test and explicit approval for the bounded search.
- [ ] Confirm endpoints before bisecting an isolated history. Handle skips, timeouts and non-reproducible results.
- [ ] Save each revision and verdict. Report candidates with uncertainty when evidence is incomplete.
- [ ] Check a synthetic history with a known regression and verify the original HEAD and worktree never change.

## Live embedding verification

**Priority P1.** Verify the experimental local encoder on CPU.

- [ ] Record tested Python, CPU PyTorch, Sentence Transformers and model versions.
- [ ] Load a trusted local all-MiniLM-L6-v2 snapshot offline and check output shape, normalization and repeated-query stability.
- [ ] Verify cache reuse, invalidation on content or model changes and fallback if the model is missing.
- [ ] Publish reproducible memory and latency measurements on an explicitly documented hardware class.

## FAISS semantic retrieval validation

**Priority P1.** Depends on a verified encoder.

- [ ] Compare FAISS CPU inner-product results with a NumPy reference on identical normalized vectors.
- [ ] Test ties, empty inputs, small indexes, changed files and cross-repository isolation.
- [ ] Verify deterministic fallback without FAISS and measure ranking differences after reciprocal rank fusion.
- [ ] Record compatible versions, tolerances and timing in the retrieval methodology.

## Real-world benchmark evaluation

**Priority P1.** Establish a reproducible fault-localization baseline.

- [ ] Select redistributable or reference-only public bug cases. Document licenses, revisions, issue text and expected locations.
- [ ] Prevent future-fix leakage by indexing only pre-fix snapshots.
- [ ] Compare keyword, graph and hybrid ranking with top-k recall, mean reciprocal rank and latency.
- [ ] Publish the evaluation command, dataset manifest, configuration, limitations and aggregate results without private code.

## Security hardening

**Priority P0.** Reduce risk from untrusted project data before broadening usage.

- [ ] Document trust boundaries for local folders, Git metadata, remote clones, issue links and model output.
- [ ] Bound clone transfer, disk usage, parsing work and subprocess output. Validate safe cleanup after interruption.
- [ ] Add regression coverage for path containment, symlink changes, sensitive file exclusions, origin checks and report redaction.
- [ ] Document residual risks and a private reporting process. Keep the local API loopback-only.

## Performance optimization

**Priority P2.** Focus on measured bottlenecks.

- [ ] Measure cold index, unchanged re-index, single-file re-index, search and graph response times on small and large synthetic projects.
- [ ] Record peak memory, workload sizes and repeatable baselines before selecting an optimization.
- [ ] Compare before and after results with unchanged retrieval, evidence and isolation tests.
- [ ] Document regression thresholds and add a repeatable performance check.

## Frontend improvements

**Priority P2.** Make large graphs and evidence records easier to navigate.

- [ ] Add graph filtering, accessible tabular alternatives and clear truncation indicators.
- [ ] Support keyboard navigation, visible focus and readable narrow-screen layouts.
- [ ] Distinguish verified references, hypotheses, rejected proposals and unavailable services in the UI.
- [ ] Add browser regression tests for empty indexes, interrupted jobs, unavailable models and replay exports using synthetic data.
