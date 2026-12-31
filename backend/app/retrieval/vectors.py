"""Persist normalized vectors, rebuilding the flat search structure from current files only."""

import math
from functools import lru_cache
from threading import Lock

from sqlalchemy import JSON, bindparam, text

from ..core.config import settings
from ..database.connection import Session
from ..ingestion.indexer import digest

lock = Lock()


@lru_cache(maxsize=1)
def encoder(path):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(path, device="cpu", local_files_only=True, trust_remote_code=False)


def rank(matrix, query):
    try:
        import faiss
        import numpy as np
    except ImportError:
        return sorted(range(len(matrix)), key=lambda i: -math.sumprod(matrix[i], query))[:20]
    index = faiss.IndexFlatIP(len(query))
    index.add(np.asarray(matrix, dtype="float32"))
    return index.search(np.asarray([query], dtype="float32"), min(20, len(matrix)))[1][0]


def retrieve(query, chunks):
    if not chunks or len(chunks) > 3000 or not lock.acquire(blocking=False):
        raise ValueError("Embedding capacity")
    try:
        path = str(settings.embeddings.resolve(strict=True))
        model = encoder(path)
        keys = [(f.id, digest(path + "\0" + body)) for f, body in chunks]
        cache = {}
        with Session() as db:
            for file_id in dict.fromkeys(k[0] for k in keys):
                for key, vector in db.execute(
                    text("SELECT key,embedding FROM vectors WHERE file=:file").columns(
                        embedding=JSON
                    ),
                    {"file": file_id},
                ):
                    cache[file_id, key] = vector
        missing = {k: body for k, (_, body) in zip(keys, chunks, strict=True) if k not in cache}
        if missing:
            encoded = model.encode(list(missing.values()), batch_size=16, normalize_embeddings=True)
            rows = []
            for key, vector in zip(missing, encoded, strict=True):
                cache[key] = list(map(float, vector))
                rows.append({"file": key[0], "key": key[1], "v": cache[key]})
            with Session.begin() as db:
                db.execute(
                    text("INSERT OR IGNORE INTO vectors VALUES (:file,:key,:v)").bindparams(
                        bindparam("v", type_=JSON)
                    ),
                    rows,
                )
        q = model.encode([query], normalize_embeddings=True)[0]
        return rank([cache[k] for k in keys], list(map(float, q)))
    finally:
        lock.release()
