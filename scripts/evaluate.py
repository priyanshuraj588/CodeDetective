"""Pinned public bug snapshots. Only read Python source as inert data."""

import argparse
import hashlib
import os
import statistics
import tarfile
import tempfile
import time
from pathlib import Path

from alembic.command import upgrade
from alembic.config import Config

CASES = [
    (
        "requests",
        "0fca71bdcd141a5651a74a4863fe179926783896",
        "f8f24bed6c53068f19860f848b7db4a74841d7c002fa3cd95dcf59213ea5fdeb",
        [
            (
                "multipart upload with bytes file name",
                [
                    "requests.utils.guess_filename",
                    "requests.models.RequestEncodingMixin._encode_files",
                ],
            ),
            (
                "Attachment label disappears when sending a binary stream",
                [
                    "requests.utils.guess_filename",
                    "requests.models.RequestEncodingMixin._encode_files",
                ],
            ),
        ],
    ),
    (
        "requests",
        "0b401c76b6e80a4eecf3c690085b2553f6e261ca",
        "3c743356e546b04e22022a12bb1986643279b904427dda954edd2420b6b94ad0",
        [
            (
                "prepare_body stream detection for a file wrapper",
                ["requests.models.PreparedRequest.prepare_body"],
            ),
            (
                "Posting a wrapped object mistakenly treats it as an iterator",
                ["requests.models.PreparedRequest.prepare_body"],
            ),
        ],
    ),
    (
        "flask",
        "514fc6b3e8402e4c646d5284e97a4f0ab50a7c4b",
        "ae847fae876e263cd7552e2261a5787b0ca61730d88ff9f3eb43cb5f633544db",
        [
            (
                "IPv6 server name port fails when starting the development server",
                ["flask.app.Flask.run"],
            ),
            (
                "The test client loses its session cookie on a bracketed host address",
                ["flask.testing.FlaskClient.session_transaction"],
            ),
            (
                "IPv6 address breaks both the server and session_transaction",
                ["flask.app.Flask.run", "flask.testing.FlaskClient.session_transaction"],
            ),
        ],
    ),
]


def materialize(root, name, revision, checksum):
    archive = Path("data/evaluation") / (revision + ".tar.gz")
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != checksum:
            raise ValueError("Unexpected archive")
    folder = root / revision
    folder.mkdir()
    with tarfile.open(archive) as tar:
        for member in tar:
            path = Path(member.name)
            if not (
                member.isfile()
                and path.suffix == ".py"
                and path.parts[:3] == (name + "-" + revision, "src", name)
            ):
                continue
            if ".." in path.parts or member.size > 300000:
                raise ValueError("Unsafe archive entry")
            target = folder / Path(*path.parts[2:])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(tar.extractfile(member).read())
    return folder


def evaluate(root, semantic):
    os.environ.update(
        CD_DATA=str(root / "db"),
        CD_SANDBOX_ENABLED="false",
        HF_HUB_OFFLINE="1",
        LANGSMITH_TRACING="false",
        LANGCHAIN_TRACING_V2="false",
        OMP_NUM_THREADS="2",
        OPENBLAS_NUM_THREADS="1",
        TOKENIZERS_PARALLELISM="false",
    )
    from backend.app.agents.workflow import run
    from backend.app.core.config import settings
    from backend.app.database.connection import Session
    from backend.app.ingestion.indexer import index
    from backend.app.retrieval.hybrid_search import context, search

    upgrade(Config("alembic.ini"), "head")
    settings.embeddings = Path("data/minilm") if semantic else None
    modes = ["keyword", "semantic", "hybrid"] if semantic else ["keyword", "hybrid"]
    metrics = {m: [] for m in modes}
    latencies = []

    def progress(_):
        pass

    for name, revision, checksum, queries in CASES:
        folder = materialize(root, name, revision, checksum)
        settings.approved = [folder]
        rid = index(str(folder), progress)["repository"]
        with Session() as db:
            ctx = context(db, rid)
            print(name, revision[:9], len(ctx[0]), "symbols", flush=True)
            if semantic:
                start = time.perf_counter()
                search(db, rid, "warmup", ctx, "semantic")
                print(
                    "encoder and index warmup seconds",
                    round(time.perf_counter() - start, 3),
                    flush=True,
                )
            for query, truth in queries:
                if not set(truth) <= ctx[0].keys():
                    raise ValueError(set(truth) - ctx[0].keys())
                for mode in modes:
                    start = time.perf_counter()
                    hits, channels = search(db, rid, query, ctx, mode)
                    elapsed = (time.perf_counter() - start) * 1000
                    if semantic and mode != "keyword" and "semantic" not in channels:
                        raise RuntimeError("Semantic channel unavailable")
                    ranks = [i for i, h in enumerate(hits[:5], 1) if h["id"] in truth]
                    metrics[mode].append(
                        (
                            len(ranks) / len(truth),
                            1 / min(ranks) if ranks else 0,
                            int(1 in ranks),
                            elapsed,
                        )
                    )
                    print(mode, ranks, query, flush=True)
                start = time.perf_counter()
                run(rid, query, False, progress)
                latencies.append((time.perf_counter() - start) * 1000)
    for mode, rows in metrics.items():
        print(
            mode,
            "recall@5 MRR@5 top1 median_ms",
            *[
                round((statistics.median if i == 3 else statistics.mean)(col), 4)
                for i, col in enumerate(zip(*rows, strict=True))
            ],
        )
    print("investigation median_ms", round(statistics.median(latencies), 2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--semantic", action="store_true")
    with tempfile.TemporaryDirectory() as directory:
        evaluate(Path(directory), parser.parse_args().semantic)
