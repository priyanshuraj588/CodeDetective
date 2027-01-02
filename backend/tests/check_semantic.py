"""Opt-in CPU integration with installed FAISS and a trusted MiniLM snapshot."""

import os
import resource
import time
from pathlib import Path

import numpy as np
from alembic.command import upgrade
from alembic.config import Config
from sqlalchemy import text

from backend.app.core.config import settings
from backend.app.database.connection import Session
from backend.app.ingestion.indexer import index
from backend.app.retrieval import vectors
from backend.app.retrieval.hybrid_search import context, search


def test_live_cpu_and_persistent_index(tmp_path, monkeypatch):
    import faiss
    import torch

    assert torch.version.cuda is None
    faiss.omp_set_num_threads(2)
    torch.set_num_threads(2)
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setattr(settings, "embeddings", Path(os.getenv("CD_EMBEDDINGS", "data/minilm")))
    monkeypatch.setattr(settings, "approved", [tmp_path])
    upgrade(Config("alembic.ini"), "head")
    file = tmp_path / "fees.py"
    file.write_text('def delivery_cost():\n    """Shipping price for a package."""\n    return 5\n')
    (tmp_path / "calendar.py").write_text("def next_day(day): return day+1\n")

    def refresh():
        return index(str(tmp_path), lambda _: None)["repository"]

    rid = refresh()

    def find():
        with Session() as db:
            hits, channels = search(db, rid, "parcel postage", context(db, rid), "semantic")
            assert channels == ["semantic"] and hits[0]["path"] == "fees.py"
            return db.execute(
                text("SELECT file,key,embedding FROM vectors ORDER BY file,key")
            ).all()

    start = time.perf_counter()
    first = find()
    cold = time.perf_counter() - start
    model = vectors.encoder(vectors.model_key())
    sample = ["delivery cost"]
    a = model.encode(sample, normalize_embeddings=True)
    b = model.encode(sample, normalize_embeddings=True)
    assert a.shape == (1, 384)
    np.testing.assert_allclose(np.linalg.norm(a, axis=1), 1.0, atol=1e-5)
    np.testing.assert_allclose(a, b, atol=1e-6)
    start = time.perf_counter()
    assert find() == first
    print(
        f"CPU retrieval cold {cold:.3f}s, cached {time.perf_counter() - start:.3f}s, peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss} KiB"
    )
    del model
    assert len(first) == 2
    with Session.begin() as db:
        db.execute(
            text(
                "CREATE TRIGGER block_rewrite BEFORE INSERT ON vectors BEGIN SELECT RAISE(ABORT, 'unexpected re-encoding'); END"
            )
        )
    vectors.encoder.cache_clear()
    assert find() == first
    with Session.begin() as db:
        db.execute(text("DROP TRIGGER block_rewrite"))
    file.write_text(file.read_text().replace("5", "8"))
    assert refresh() == rid
    updated = find()
    assert len(set(first) & set(updated)) == 1
    with Session.begin() as db:
        db.execute(text("DELETE FROM repositories WHERE id=:rid"), {"rid": rid})
        assert db.scalar(text("SELECT count(*) FROM vectors")) == 0


def test_faiss_reference():
    import faiss

    assert faiss.IndexFlatIP
    matrix = np.random.default_rng(42).normal(size=(50, 384)).astype("float32")
    matrix /= np.linalg.norm(matrix, axis=1, keepdims=True)
    q = matrix[0]
    assert vectors.rank(matrix.tolist(), q.tolist()) == np.argsort(-(matrix @ q))[:20].tolist()
    assert vectors.rank([[1.0, 0.0]] * 25, [1.0, 0.0]) == list(range(20))
