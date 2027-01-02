"""Run with .venv/bin/python -m scripts.benchmark from the project root."""

import argparse
import os
import resource
import statistics
import tempfile
import time
from pathlib import Path

from alembic.command import upgrade
from alembic.config import Config


def measure(fn, *args):
    start = time.perf_counter()
    result = fn(*args)
    return round((time.perf_counter() - start) * 1000, 2), result


def run(storage, check=False):
    os.environ.update(CD_DATA=str(storage / "index"), CD_SANDBOX_ENABLED="false")
    from backend.app.agents.workflow import run as investigate
    from backend.app.analysis.dependency_graph import network
    from backend.app.core.config import settings
    from backend.app.database.connection import Session
    from backend.app.ingestion.indexer import index
    from backend.app.retrieval.hybrid_search import context, search

    upgrade(Config("alembic.ini"), "head")
    settings.embeddings = None

    def progress(_):
        pass

    for count in (5, 100):
        folder = storage / str(count)
        folder.mkdir()
        settings.approved = [folder]
        for i in range(count):
            (folder / f"fees{i}.py").write_text(
                f"def charge{i}(value):\n    return value * {i}\n\ndef quote{i}():\n    return charge{i}(2)\n"
            )
        cold, result = measure(index, str(folder), progress)
        rid = result["repository"]
        warm, _ = measure(index, str(folder), progress)
        (folder / "fees0.py").write_text("def charge0(value):\n    return value\n")
        change, _ = measure(index, str(folder), progress)
        with Session() as db:
            load, ctx = measure(context, db, rid)
            graph, _ = measure(network, *ctx[:2])
            ranks = []
            latency = []
            for i in range(count):
                ms, (hits, _) = measure(search, db, rid, f"charge{i} incorrect", ctx)
                latency.append(ms)
                ranks.append(
                    next(
                        (r for r, h in enumerate(hits[:5], 1) if h["id"] == f"fees{i}.charge{i}"), 0
                    )
                )
        investigation, _ = measure(investigate, rid, "charge1 incorrect", False, progress)
        print(
            count,
            cold,
            warm,
            change,
            load,
            graph,
            statistics.median(latency),
            investigation,
            sum(bool(r) for r in ranks) / count,
            sum(1 / r for r in ranks if r) / count,
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            flush=True,
        )
        if check and (
            not all(rank == 1 for rank in ranks)
            or cold > 250 * count
            or warm > 150 * count
            or change > 150 * count
            or statistics.median(latency) > 25
            or investigation > 500
        ):
            raise SystemExit(
                f"{count} files exceeded the local smoke budget. Recheck on an idle host."
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check", action="store_true", help="Check the documented authored workload budgets"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as root:
        run(Path(root), args.check)
