# Offline measurements

Run `.venv/bin/python -m scripts.benchmark` from the root. The script generates temporary Python source files and a new SQLite index. It never imports the generated files. Each file has a uniquely numbered charge function and caller. One edit removes the caller in the first file before retrieval. Embeddings and AI are disabled.

One run on Debian 13, Intel i5-8300H, eight logical CPUs, 7.6 GiB RAM, Python 3.13.5 and SQLite 3.46.1. Times are milliseconds except peak resident memory in KiB. The script prints the following columns in order.

| Files | Initial index | Unchanged | One edit | Load context | Build graph | Median search | Investigation | Recall@5 | MRR@5 | Peak RSS |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 372.91 | 201.57 | 239.65 | 3.47 | 0.25 | 0.97 | 12.72 | 1.00 | 1.00 | 120364 |
| 100 | 7498.80 | 3778.61 | 3648.94 | 5.82 | 0.44 | 2.18 | 17.29 | 1.00 | 1.00 | 125228 |

Search calls reuse loaded context. Each query names one function followed by “incorrect”. Recall counts the expected qualified symbol in the first five results. Reciprocal rank is zero for misses and 1/rank otherwise. The graph column measures NetworkX construction from resolved edges. Investigation includes retrieval, analysis and persistence. RSS is the parent process high-water mark across both cases and excludes parser subprocesses. Timing excludes HTTP, queueing, browser rendering and model generation.

The repeated source filter still launches a process per file, including unchanged inputs. Treat these measurements as a baseline. They cannot establish performance on large projects, semantic retrieval quality or real fault localization.
