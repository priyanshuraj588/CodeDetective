# Offline measurements

Run `.venv/bin/python -m scripts.benchmark` from the root. The script generates temporary Python source files and a new SQLite index. It never imports the generated files. Each file has a uniquely numbered charge function and caller. One edit removes the caller in the first file before retrieval. Embeddings and AI are disabled.

One run on Debian 13, Intel i5-8300H, eight logical CPUs, 7.6 GiB RAM, Python 3.13.5 and SQLite 3.46.1. Times are milliseconds except peak resident memory in KiB. The script prints the following columns in order.

| Files | Initial index | Unchanged | One edit | Load context | Build graph | Median search | Investigation | Recall@5 | MRR@5 | Peak RSS |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 372.91 | 201.57 | 239.65 | 3.47 | 0.25 | 0.97 | 12.72 | 1.00 | 1.00 | 120364 |
| 100 | 7498.80 | 3778.61 | 3648.94 | 5.82 | 0.44 | 2.18 | 17.29 | 1.00 | 1.00 | 125228 |

Search calls reuse loaded context. Each query names one function followed by “incorrect”. Recall counts the expected qualified symbol in the first five results. Reciprocal rank is zero for misses and 1/rank otherwise. The graph column measures NetworkX construction from resolved edges. Investigation includes retrieval, analysis and persistence. RSS is the parent process high-water mark across both cases and excludes parser subprocesses. Timing excludes HTTP, queueing, browser rendering and model generation.

The repeated source filter still launches a process per file, including unchanged inputs. Treat these measurements as a baseline. They cannot establish performance on large projects, semantic retrieval quality or real fault localization.

## Public defect evaluation

Three pinned pre-fix source snapshots cover seven authored queries. Each package comes from the first parent of a public fix. [Requests upload names](https://github.com/psf/requests/commit/411597aec6a58dd07c89e27edfd3c092fc5a9cb8) touches two relevant definitions, [Requests stream handling](https://github.com/psf/requests/commit/6404f345e562d962abe6700a1c357ec1e7e18232) touches one and [Flask IPv6 handling](https://github.com/pallets/flask/commit/05e9c6bd630ecf4ec0ec884b1fc7901663737bc7) touches two. Requests uses Apache-2.0 and Flask uses BSD-3-Clause. No upstream code is distributed here.

After [optional setup](setup.md#cpu-semantic-preview), run from the root.

```bash
./scripts/fetch-evaluation.sh
.venv-semantic/bin/python -m scripts.evaluate --semantic
```

The fetcher contacts GitHub only for the three archives. The [manifest and evaluation code](../scripts/evaluate.py) pin revisions, archive SHA-256, queries and expected qualified symbols. A changed archive requires independent review. The evaluator copies only regular Python files under the package source directory into a temporary workspace, never imports them and never runs their tests. It excludes upstream tests, docs and Git history. Omit --semantic for the offline keyword and graph comparison after downloading the data.

| Mode | Mean Recall@5 | MRR@5 | Top-one hits | Median retrieval |
|---|---:|---:|---:|---:|
| Keyword | 0.5714 | 0.5714 | 3/7 | 11.00 ms |
| MiniLM and FAISS | 0.6429 | 0.3095 | 1/7 | 318.98 ms |
| Hybrid | 0.6429 | 0.6429 | 4/7 | 316.91 ms |

Recall averages the fraction of expected symbols retrieved per query. MRR uses the first relevant rank, or zero outside the first five. Top-one counts any expected symbol at rank one. Two ambiguous queries about a disappearing attachment label and a wrapped object mistaken for an iterator missed in every mode. The multi-file IPv6 query retrieved only one of its two expected definitions in the top five.

The final workflow rerun on the hardware above used PyTorch 2.16.0+cpu, Sentence Transformers 6.3.0, FAISS CPU 1.16.1, NumPy 2.6.0, two OpenMP threads and one OpenBLAS thread. The three indexes had 339, 338 and 465 symbols. Encoder and cache warmup took 15.96, 13.31 and 18.08 seconds respectively. Retrieval includes common search preparation, mode selection and excerpt assembly with context already loaded. Semantic requests include model fingerprinting, vector loading and flat index reconstruction. Median hybrid investigation including persistence was 358.35 ms without Qwen. An independent live pricing investigation took 23.04 s with Qwen from browser submission to a rendered citation.

This is a small convenience sample. Queries were written with knowledge of upstream fixes, some include identifiers and related queries share code. No confidence interval, held-out generalization claim or runtime reproduction is implied. Timings are local observations under varying laptop load.

## Final local regression check

The earlier authored baseline above predates this completion pass. On the same laptop the following runs used the same script workload, including a fresh temporary database each time. Individual runs vary with CPU scheduling and memory pressure.

| Run | Files | Cold ms | Unchanged ms | Edited ms | Context ms | Graph ms | Median search ms | Report ms | Recall@5 | MRR@5 | Parent RSS KiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Before retrieval changes | 5 | 434 | 196 | 244 | 3.76 | 0.30 | 0.64 | 14.39 | 1 | 1 | 120580 |
| Before retrieval changes | 100 | 8391 | 3957 | 3881 | 9.33 | 0.38 | 2.13 | 23.20 | 1 | 1 | 125212 |
| Final check | 5 | 517 | 229 | 258 | 3.58 | 0.27 | 0.53 | 12.60 | 1 | 1 | 120716 |
| Final check | 100 | 7416 | 3546 | 3573 | 8.75 | 0.44 | 2.92 | 27.95 | 1 | 1 | 125556 |

Run `.venv/bin/python -m scripts.benchmark --check`. Both sizes passed the local smoke thresholds of 250 ms per file initially, 150 ms per file on repeat scans, 25 ms median retrieval and 500 ms for one investigation. Each uniquely named function must rank first. These broad checks catch severe regressions. They do not establish a speedup or predict large-project performance.

With two CPU threads, the separate two-file MiniLM test measured 3.463 s for the first semantic search and 276 ms for a cached repeat. Peak parent RSS at that checkpoint was 608688 KiB including the Python test runtime. Run `HF_HUB_OFFLINE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 .venv-semantic/bin/pytest -qs backend/tests/check_semantic.py`. Checks require 384 dimensions, unit norm within 1e-5 and repeated output agreement with absolute tolerance 1e-6. Production rejects squared norms outside 1 ± 0.0001. FAISS top-20 ordering matched NumPy exactly on 50 seeded vectors. Exact ties use the original row order. The seven-query comparison above preceded the additional norm guard. The final live CPU test and application search passed with that guard enabled.
