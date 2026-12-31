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
| Keyword | 0.5714 | 0.5714 | 3/7 | 12.20 ms |
| MiniLM and FAISS | 0.6429 | 0.3095 | 1/7 | 327.65 ms |
| Hybrid | 0.6429 | 0.6429 | 4/7 | 328.09 ms |

Recall averages the fraction of expected symbols retrieved per query. MRR uses the first relevant rank, or zero outside the first five. Top-one counts any expected symbol at rank one. Two ambiguous queries about a disappearing attachment label and a wrapped object mistaken for an iterator missed in every mode. The multi-file IPv6 query retrieved only one of its two expected definitions in the top five.

One run on the hardware above used PyTorch 2.16.0+cpu, Sentence Transformers 6.3.0, FAISS CPU 1.16.1, NumPy 2.6.0, two OpenMP threads and one OpenBLAS thread. The three indexes had 339, 338 and 465 symbols. Encoder and cache warmup took 20.55, 11.36 and 17.67 seconds respectively. Retrieval includes common search preparation, mode selection and excerpt assembly with context already loaded. Semantic requests include model fingerprinting, vector loading and flat index reconstruction. Median hybrid investigation including persistence was 362.03 ms without Qwen. An independent live pricing investigation took 20.95 s with Qwen and request polling.

This is a small convenience sample. Queries were written with knowledge of upstream fixes, some include identifiers and related queries share code. No confidence interval, held-out generalization claim or runtime reproduction is implied. Timings are local observations under varying laptop load.
